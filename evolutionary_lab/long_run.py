"""Long unattended evolution runs with an optional local-model proposer.

Two arms share everything except where children come from:

- ``random``: children come from the existing mutate/crossover operators.
- ``ollama``: children are proposed by a local model served by Ollama.

Deterministic code still owns the grammar, admission, backtest, fitness,
selection and evidence ledger. The model only ever sees training fitness.
The validation split is reported each generation but never used for selection.
The test split is touched once, in the final record.

Commands::

    python3 -m evolutionary_lab.long_run run --arm ollama --model gemma3:1b \
        --generations 2000 --output runs/long-ollama-1b.jsonl
    python3 -m evolutionary_lab.long_run status runs/long-ollama-1b.jsonl
    python3 -m evolutionary_lab.long_run grid --output runs/grid-ceiling.jsonl

Running ``run`` again with the same arguments continues a paused run.
Creating the file ``<output>.stop`` pauses a run after its current generation.
"""

from __future__ import annotations

import argparse
import hashlib
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import random
import signal
import subprocess
import sys
import time
from typing import Any, Callable, Protocol
import urllib.error
import urllib.request

from .evidence import EvidenceLedger, verify_ledger
from .evolution import FitnessWeights, RankedCandidate, _fitness
from .generators import RandomStrategyGenerator, crossover, mutate
from .market import MarketSplits, chronological_split, market_hash, synthetic_market
from .simulator import DeterministicBacktester
from .telemetry import sample
from .types import StrategySpec, parse_strategy_json

SCHEMA_VERSION = "long_run_v1"
FIELDS = (
    "fast_window",
    "slow_window",
    "entry_threshold_bps",
    "exit_threshold_bps",
    "max_position_bps",
)
EXIT_OLLAMA_UNAVAILABLE = 3


# ----------------------------------------------------------------- config


@dataclass(frozen=True)
class RunConfig:
    arm: str
    seed: int = 20260927
    bars: int = 360
    population: int = 24
    elite_count: int = 4
    generations: int = 500
    model: str | None = None
    ollama_url: str = "http://127.0.0.1:11434"
    temperature: float = 0.8
    attempts_per_slot: int = 5
    max_output_tokens: int = 120
    feedback: bool = False
    replicate: int = 0

    def __post_init__(self) -> None:
        if self.arm not in {"random", "ollama"}:
            raise ValueError("ARM_MUST_BE_RANDOM_OR_OLLAMA")
        if self.arm == "ollama" and not self.model:
            raise ValueError("OLLAMA_ARM_NEEDS_MODEL")
        if self.population < 2 or not 1 <= self.elite_count < self.population:
            raise ValueError("INVALID_POPULATION_OR_ELITES")
        if self.generations < 1 or self.attempts_per_slot < 1:
            raise ValueError("INVALID_LIMITS")
        if self.feedback and self.arm != "ollama":
            raise ValueError("FEEDBACK_NEEDS_OLLAMA_ARM")
        if self.replicate < 0:
            raise ValueError("REPLICATE_MUST_NOT_BE_NEGATIVE")

    def frozen(self) -> dict[str, Any]:
        """Fields that must match when a paused run is continued."""
        values = asdict(self)
        if self.arm == "random":
            for key in ("model", "ollama_url", "temperature", "max_output_tokens"):
                values.pop(key)
        values.pop("ollama_url", None)  # where the server lives is not part of the design
        # Defaults are left out so v1 ledgers (made before these fields existed) still match.
        if not self.feedback:
            values.pop("feedback")
        if self.replicate == 0:
            values.pop("replicate")
        return values


def max_slow_window(splits: MarketSplits) -> int:
    """Largest slow window that every split can backtest."""
    shortest = min(len(splits.train), len(splits.validation), len(splits.test))
    return shortest - 3


def admit(strategy: StrategySpec, limit: int) -> str | None:
    """Deterministic admission. Returns a rejection code or None."""
    if strategy.slow_window > limit:
        return "SLOW_WINDOW_TOO_LONG_FOR_MARKET"
    return None


# ---------------------------------------------------------------- proposers


@dataclass
class ProductionStats:
    """How one generation's children were produced."""

    source: str
    slots: int = 0
    attempts: int = 0
    accepted: int = 0
    invalid: int = 0
    duplicate_in_generation: int = 0
    novel: int = 0
    unfilled: int = 0
    model_calls: int = 0
    model_ms: float = 0.0
    feedback_given: int = 0
    rejection_codes: dict[str, int] = field(default_factory=dict)

    def reject(self, code: str) -> None:
        self.invalid += 1
        self.rejection_codes[code] = self.rejection_codes.get(code, 0) + 1


class Proposer(Protocol):
    name: str

    def propose(
        self,
        elites: list[RankedCandidate],
        rng: random.Random,
        limit: int,
        taken: list[StrategySpec],
        feedback: tuple[str, str] | None = None,
    ) -> tuple[StrategySpec | None, str | None]:
        """Return (strategy, None) or (None, rejection_code).

        feedback, when given, is (rejected proposal text, plain-language reason).
        """


class OperatorProposer:
    name = "mutate-crossover"

    def propose(self, elites, rng, limit, taken, feedback=None):
        parents = [item.strategy for item in elites]
        if rng.random() < 0.25:
            return crossover(rng.choice(parents), rng.choice(parents), rng), None
        return mutate(rng.choice(parents), rng), None


class OllamaUnavailable(RuntimeError):
    pass


class OllamaClient:
    def __init__(self, url: str, timeout_s: float = 300.0):
        self.url = url.rstrip("/")
        self.timeout_s = timeout_s

    def _request(self, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            self.url + path,
            data=data,
            headers={"Content-Type": "application/json"},
            method="GET" if body is None else "POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as exc:
            raise OllamaUnavailable(str(exc)) from exc

    def model_identity(self, model: str) -> dict[str, Any]:
        tags = self._request("/api/tags")
        for entry in tags.get("models", []):
            if entry.get("name") == model or entry.get("model") == model:
                details = entry.get("details", {})
                return {
                    "name": entry.get("name"),
                    "digest": entry.get("digest"),
                    "size_bytes": entry.get("size"),
                    "parameter_size": details.get("parameter_size"),
                    "quantization_level": details.get("quantization_level"),
                    "family": details.get("family"),
                }
        raise ValueError(f"MODEL_NOT_PULLED: run 'ollama pull {model}' first")

    def generate(self, body: dict[str, Any]) -> dict[str, Any]:
        return self._request("/api/generate", body)


PROMPT = """You propose trading strategies for a simulator.
A strategy is a JSON object with five integer fields:
- fast_window: at least 2
- slow_window: more than fast_window and at most {limit}
- entry_threshold_bps: 0 to 1000
- exit_threshold_bps: 0 to 1000
- max_position_bps: 0 to 10000

Higher fitness is better. The best strategies so far, with their fitness:
{elites}
{taken}{feedback}
Propose one new strategy that you expect to have higher fitness.
It must differ from every strategy listed. Reply with the JSON object only."""

TAKEN_BLOCK = """
Already proposed this round, not yet scored (do not repeat these):
{lines}
"""

FEEDBACK_BLOCK = """
Your previous proposal was rejected: {rejected}
Reason: {reason}.
"""

# One fixed sentence per rejection code. {limit} is the market's longest slow window.
FEEDBACK_SENTENCES = {
    "INVALID_STRATEGY_JSON": "the reply must be one JSON object and nothing else",
    "DUPLICATE_STRATEGY_KEY": "each field may appear only once",
    "STRATEGY_FIELDS_MISMATCH": (
        "the object must have exactly these five fields: fast_window, slow_window, "
        "entry_threshold_bps, exit_threshold_bps, max_position_bps"
    ),
    "FAST_WINDOW_TOO_SMALL": "fast_window must be at least 2",
    "SLOW_WINDOW_MUST_EXCEED_FAST_WINDOW": "slow_window must be greater than fast_window",
    "ENTRY_THRESHOLD_OUT_OF_RANGE": "entry_threshold_bps must be between 0 and 1000",
    "EXIT_THRESHOLD_OUT_OF_RANGE": "exit_threshold_bps must be between 0 and 1000",
    "MAX_POSITION_OUT_OF_RANGE": "max_position_bps must be between 0 and 10000",
    "SLOW_WINDOW_TOO_LONG_FOR_MARKET": "slow_window must be at most {limit}",
    "*_MUST_BE_INTEGER": "{field} must be a whole number",
    "OTHER": "the proposal broke the strategy rules listed above",
}
REJECTED_TEXT_LIMIT = 300


def feedback_sentence(code: str, limit: int) -> str:
    if code.endswith("_MUST_BE_INTEGER"):
        field_name = code[: -len("_MUST_BE_INTEGER")]
        return FEEDBACK_SENTENCES["*_MUST_BE_INTEGER"].format(field=field_name)
    return FEEDBACK_SENTENCES.get(code, FEEDBACK_SENTENCES["OTHER"]).format(limit=limit)


OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {name: {"type": "integer"} for name in FIELDS},
    "required": list(FIELDS),
}


class OllamaProposer:
    def __init__(self, client: OllamaClient, config: RunConfig, keep_alive: str = "30m"):
        self.client = client
        self.config = config
        self.keep_alive = keep_alive
        self.name = f"ollama:{config.model}" + (":feedback" if config.feedback else "")
        self.last_call_ms = 0.0
        self.last_text = ""

    def prompt(
        self,
        elites: list[RankedCandidate],
        limit: int,
        taken: list[StrategySpec] | None = None,
        feedback: tuple[str, str] | None = None,
    ) -> str:
        lines = [
            json.dumps({**item.strategy.mapping(), "fitness": round(item.fitness, 6)})
            for item in elites
        ]
        taken_text = ""
        if taken:
            taken_text = TAKEN_BLOCK.format(
                lines="\n".join(json.dumps(item.mapping()) for item in taken)
            )
        feedback_text = ""
        if feedback:
            feedback_text = FEEDBACK_BLOCK.format(rejected=feedback[0], reason=feedback[1])
        return PROMPT.format(
            limit=limit, elites="\n".join(lines), taken=taken_text, feedback=feedback_text
        )

    def propose(self, elites, rng, limit, taken, feedback=None):
        body = {
            "model": self.config.model,
            "prompt": self.prompt(elites, limit, taken, feedback),
            "stream": False,
            "format": OUTPUT_SCHEMA,
            "keep_alive": self.keep_alive,
            "options": {
                "temperature": self.config.temperature,
                "seed": rng.randrange(2**31),
                "num_predict": self.config.max_output_tokens,
            },
        }
        started = time.perf_counter()
        reply = self.client.generate(body)
        self.last_call_ms = (time.perf_counter() - started) * 1_000
        text = reply.get("response", "")
        self.last_text = text
        try:
            return parse_strategy_json(text), None
        except ValueError as exc:
            return None, str(exc).split(":")[0] or "INVALID"


# ----------------------------------------------------------------- engine


class LongRun:
    def __init__(
        self,
        config: RunConfig,
        ledger: EvidenceLedger,
        proposer: Proposer,
        *,
        model_identity: dict[str, Any] | None = None,
        stop_requested: Callable[[], bool] = lambda: False,
        log: Callable[[str], None] = print,
        ollama_wait_s: float = 1_800.0,
        ollama_retry_s: float = 30.0,
    ):
        self.config = config
        self.ledger = ledger
        self.proposer = proposer
        self.model_identity = model_identity
        self.stop_requested = stop_requested
        self.log = log
        self.ollama_wait_s = ollama_wait_s
        self.ollama_retry_s = ollama_retry_s
        self.backtester = DeterministicBacktester()
        self.weights = FitnessWeights()
        bars = synthetic_market(seed=config.seed, count=config.bars)
        self.splits = chronological_split(bars)
        self.limit = max_slow_window(self.splits)
        self.market_hash = market_hash(bars)

    # -- helpers

    def rank(self, population: list[StrategySpec]) -> list[RankedCandidate]:
        ranked = []
        for strategy in population:
            result = self.backtester.run(self.splits.train, strategy)
            ranked.append(
                RankedCandidate(strategy, result, _fitness(strategy, result, self.weights))
            )
        return sorted(ranked, key=lambda item: (-item.fitness, item.strategy.strategy_id()))

    def _records(self) -> list[dict[str, Any]]:
        if not self.ledger.path.exists():
            return []
        with self.ledger.path.open(encoding="utf-8") as handle:
            return [json.loads(line)["payload"] for line in handle if line.strip()]

    def proposal_rng(self, generation: int) -> random.Random:
        """Random stream for making children. Replicate 0 matches v1 exactly."""
        if self.config.replicate == 0:
            rng = random.Random(f"{self.config.seed}:{generation}")
        else:
            rng = random.Random(f"{self.config.seed}:{generation}:r{self.config.replicate}")
        rng.random()  # keep the stream independent of the ranking step
        return rng

    def _propose_with_wait(self, elites, rng, taken, feedback=None):
        waited = 0.0
        while True:
            try:
                return self.proposer.propose(elites, rng, self.limit, taken, feedback)
            except OllamaUnavailable as exc:
                if waited >= self.ollama_wait_s:
                    raise
                self.log(f"Ollama not answering ({exc}); retrying in {self.ollama_retry_s:.0f}s")
                time.sleep(self.ollama_retry_s)
                waited += self.ollama_retry_s

    def produce(
        self, ranked: list[RankedCandidate], rng: random.Random, seen_ever: set[str]
    ) -> tuple[list[StrategySpec], ProductionStats]:
        elites = ranked[: self.config.elite_count]
        population = [item.strategy for item in elites]
        in_generation = {item.strategy_id() for item in population}
        slots = self.config.population - len(population)
        stats = ProductionStats(source=self.proposer.name, slots=slots)
        budget = slots * self.config.attempts_per_slot
        pending: tuple[str, str] | None = None  # feedback about the previous attempt only
        while len(population) < self.config.population and stats.attempts < budget:
            stats.attempts += 1
            given = pending if self.config.feedback else None
            if given:
                stats.feedback_given += 1
            strategy, code = self._propose_with_wait(
                elites, rng, population[len(elites):], given
            )
            pending = None
            if isinstance(self.proposer, OllamaProposer):
                stats.model_calls += 1
                stats.model_ms += self.proposer.last_call_ms
            if strategy is None:
                code = code or "INVALID"
                stats.reject(code)
                if isinstance(self.proposer, OllamaProposer):
                    raw = " ".join(self.proposer.last_text.split())[:REJECTED_TEXT_LIMIT]
                    pending = (raw or "(empty reply)", feedback_sentence(code, self.limit))
                continue
            code = admit(strategy, self.limit)
            if code:
                stats.reject(code)
                pending = (json.dumps(strategy.mapping()), feedback_sentence(code, self.limit))
                continue
            sid = strategy.strategy_id()
            if sid in in_generation:
                stats.duplicate_in_generation += 1
                continue
            in_generation.add(sid)
            population.append(strategy)
            stats.accepted += 1
            if sid not in seen_ever:
                stats.novel += 1
        stats.unfilled = self.config.population - len(population)
        return population, stats

    # -- main loop

    def _start_or_resume(self):
        records = self._records()
        if not records:
            header = {
                "kind": "long_run_header",
                "schema_version": SCHEMA_VERSION,
                "config": self.config.frozen(),
                "market_hash": self.market_hash,
                "max_slow_window": self.limit,
                "split_lengths": [len(self.splits.train), len(self.splits.validation), len(self.splits.test)],
                "fitness_weights": asdict(self.weights),
                "proposer": self.proposer.name,
                "model_identity": self.model_identity,
                "prompt_template": PROMPT if self.config.arm == "ollama" else None,
                "taken_block_template": TAKEN_BLOCK if self.config.arm == "ollama" else None,
                "output_schema": OUTPUT_SCHEMA if self.config.arm == "ollama" else None,
                "feedback": self.config.feedback,
                "replicate": self.config.replicate,
                "feedback_block_template": FEEDBACK_BLOCK if self.config.feedback else None,
                "feedback_sentences": FEEDBACK_SENTENCES if self.config.feedback else None,
                "rejected_text_limit": REJECTED_TEXT_LIMIT if self.config.feedback else None,
                "code_sha256": _code_sha256(),
                "code_revision": _git_revision(),
                "selection_uses": "train split only",
                "test_split_policy": "evaluated once, in long_run_final",
            }
            self.ledger.append(header)
            rng = random.Random(f"{self.config.seed}:init")
            population = RandomStrategyGenerator().generate(rng, self.config.population)
            stats = ProductionStats(source="random-init", slots=len(population), accepted=len(population), novel=len(population))
            return population, stats, 0, set(), 0.0

        header = records[0]
        if header.get("kind") != "long_run_header":
            raise SystemExit("This ledger was not made by long_run. Use a new --output path.")
        if header["config"] != self.config.frozen():
            raise SystemExit(
                "Settings differ from the paused run.\n"
                f"Ledger: {json.dumps(header['config'], sort_keys=True)}\n"
                f"Now:    {json.dumps(self.config.frozen(), sort_keys=True)}"
            )
        if self.model_identity and header.get("model_identity") and (
            header["model_identity"].get("digest") != self.model_identity.get("digest")
        ):
            raise SystemExit("The model digest changed since this run started. Start a new run.")
        if self.config.feedback and header.get("feedback_sentences") != FEEDBACK_SENTENCES:
            raise SystemExit("The feedback sentences changed since this run started. Start a new run.")
        if any(r.get("kind") == "long_run_final" for r in records):
            raise SystemExit("This run is already finished. Use status to read it.")
        generations = [r for r in records if r.get("kind") == "long_run_generation"]
        seen_ever = {c["strategy_id"] for r in generations for c in r["candidates"]}
        active_s = sum(r.get("generation_elapsed_s", 0.0) for r in generations)
        if not generations:
            rng = random.Random(f"{self.config.seed}:init")
            population = RandomStrategyGenerator().generate(rng, self.config.population)
            stats = ProductionStats(source="random-init", slots=len(population), accepted=len(population), novel=len(population))
            return population, stats, 0, seen_ever, active_s
        last = generations[-1]
        if last["generation"] >= self.config.generations - 1:
            # All generations ran; only the final record is missing.
            population = [StrategySpec.from_mapping(c["strategy"]) for c in last["candidates"]]
            return population, ProductionStats(source="none"), last["generation"] + 1, seen_ever, active_s
        ranked = [
            RankedCandidate(
                StrategySpec.from_mapping(c["strategy"]),
                None,  # type: ignore[arg-type]
                c["fitness"],
            )
            for c in last["candidates"]
        ]
        rng = self.proposal_rng(last["generation"])
        population, stats = self.produce(ranked, rng, seen_ever)
        self.log(f"Continuing after generation {last['generation']}.")
        return population, stats, last["generation"] + 1, seen_ever, active_s

    def run(self) -> int:
        population, stats, generation, seen_ever, active_s = self._start_or_resume()
        last_ranked: list[RankedCandidate] = []
        while generation < self.config.generations:
            started = time.perf_counter()
            before = sample().mapping()
            ranked = self.rank(population)
            champion = ranked[0]
            validation = self.backtester.run(self.splits.validation, champion.strategy)
            for item in ranked:
                seen_ever.add(item.strategy.strategy_id())
            rng = self.proposal_rng(generation)
            next_population, next_stats = (None, None)
            if generation + 1 < self.config.generations:
                try:
                    next_population, next_stats = self.produce(ranked, rng, seen_ever)
                except OllamaUnavailable as exc:
                    self._record_generation(generation, ranked, validation, stats, before, started)
                    self.ledger.append({"kind": "long_run_pause", "after_generation": generation, "reason": f"ollama unavailable: {exc}"})
                    self.log("Paused: Ollama stopped answering. Run the same command again to continue.")
                    return EXIT_OLLAMA_UNAVAILABLE
            elapsed = self._record_generation(generation, ranked, validation, stats, before, started)
            active_s += elapsed
            self.log(
                f"gen {generation}: train fitness {champion.fitness:.5f}, "
                f"validation return {validation.net_return:+.4f}, "
                f"{stats.accepted}/{stats.slots} children "
                f"({stats.invalid} invalid, {stats.duplicate_in_generation} repeats), {elapsed:.1f}s"
            )
            last_ranked = ranked
            generation += 1
            if next_population is None:
                break
            population, stats = next_population, next_stats
            if self.stop_requested():
                self.ledger.append({"kind": "long_run_pause", "after_generation": generation - 1, "reason": "stop requested"})
                self.log("Paused. Run the same command again to continue.")
                return 0

        champion = last_ranked[0] if last_ranked else self.rank(population)[0]
        final = {
            "kind": "long_run_final",
            "generations": self.config.generations,
            "active_hours": round(active_s / 3600, 3),
            "champion": champion.strategy.mapping(),
            "champion_id": champion.strategy.strategy_id(),
            "train_fitness": champion.fitness,
            "validation": self.backtester.run(self.splits.validation, champion.strategy).summary(),
            "test": self.backtester.run(self.splits.test, champion.strategy).summary(),
            "distinct_strategies_evaluated": len(seen_ever),
        }
        self.ledger.append(final)
        self.log(f"Finished. Test return {final['test']['net_return']:+.4f}.")
        return 0

    def _record_generation(self, generation, ranked, validation, stats, before, started) -> float:
        elapsed = time.perf_counter() - started
        self.ledger.append(
            {
                "kind": "long_run_generation",
                "generation": generation,
                "production": asdict(stats),
                "candidates": [
                    {
                        "rank": i + 1,
                        "strategy": item.strategy.mapping(),
                        "strategy_id": item.strategy.strategy_id(),
                        "fitness": item.fitness,
                        "net_return": item.result.net_return,
                        "max_drawdown": item.result.max_drawdown,
                        "trades": item.result.trades,
                    }
                    for i, item in enumerate(ranked)
                ],
                "champion_validation": validation.summary(),
                "telemetry_before": before,
                "telemetry_after": sample().mapping(),
                "generation_elapsed_s": elapsed,
            }
        )
        return elapsed


def _code_sha256() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def _git_revision() -> str | None:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5,
            cwd=Path(__file__).resolve().parent,
        )
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


# ---------------------------------------------------------------- commands


def cmd_run(args: argparse.Namespace) -> int:
    config = RunConfig(
        arm=args.arm,
        seed=args.seed,
        bars=args.bars,
        population=args.population,
        elite_count=args.elites,
        generations=args.generations,
        model=args.model if args.arm == "ollama" else None,
        ollama_url=args.ollama_url,
        temperature=args.temperature,
        feedback=args.feedback,
        replicate=args.replicate,
    )
    output = Path(args.output)
    stop_file = Path(str(output) + ".stop")
    if stop_file.exists():
        stop_file.unlink()

    interrupted = {"flag": False}

    def on_signal(signum, frame):
        if interrupted["flag"]:
            raise KeyboardInterrupt
        interrupted["flag"] = True
        print("Stopping after this generation (press again to stop at once).", flush=True)

    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)

    identity = None
    if config.arm == "ollama":
        client = OllamaClient(config.ollama_url)
        try:
            identity = client.model_identity(config.model)
        except OllamaUnavailable as exc:
            print(f"Cannot reach Ollama at {config.ollama_url}: {exc}", file=sys.stderr)
            return EXIT_OLLAMA_UNAVAILABLE
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        proposer: Proposer = OllamaProposer(client, config)
    else:
        proposer = OperatorProposer()

    runner = LongRun(
        config,
        EvidenceLedger(output),
        proposer,
        model_identity=identity,
        stop_requested=lambda: interrupted["flag"] or stop_file.exists(),
        log=lambda line: print(time.strftime("%H:%M:%S"), line, flush=True),
    )
    return runner.run()


def cmd_status(args: argparse.Namespace) -> int:
    path = Path(args.ledger)
    if not path.exists():
        print(f"No run at {path}.")
        return 2
    check = verify_ledger(path)
    with path.open(encoding="utf-8") as handle:
        records = [json.loads(line)["payload"] for line in handle if line.strip()]
    if not records or records[0].get("kind") != "long_run_header":
        print("Not a long_run ledger.")
        return 2
    header = records[0]
    gens = [r for r in records if r.get("kind") == "long_run_generation"]
    final = next((r for r in records if r.get("kind") == "long_run_final"), None)
    cfg = header["config"]
    print(f"Ledger ok: {check['records']} records")
    extras = []
    if cfg.get("model"):
        extras.append(cfg["model"])
    if cfg.get("feedback"):
        extras.append("feedback")
    if cfg.get("replicate"):
        extras.append(f"replicate {cfg['replicate']}")
    print(f"Arm: {cfg['arm']}" + (f" ({', '.join(extras)})" if extras else ""))
    print(f"Generations: {len(gens)} of {cfg['generations']}")
    if gens:
        last = gens[-1]
        champ = last["candidates"][0]
        secs = [g["generation_elapsed_s"] for g in gens[-20:]]
        per_gen = sum(secs) / len(secs)
        remaining = (cfg["generations"] - len(gens)) * per_gen / 3600
        print(f"Best train fitness: {champ['fitness']:.5f}")
        print(f"Its validation return: {last['champion_validation']['net_return']:+.4f}")
        print(f"Seconds per generation (last 20): {per_gen:.1f}")
        if not final:
            print(f"Estimated hours left: {remaining:.1f}")
        produced = [g["production"] for g in gens[1:]]
        if produced:
            total = lambda key: sum(p[key] for p in produced)
            print(
                f"Children: {total('accepted')} accepted, {total('novel')} new, "
                f"{total('invalid')} invalid, {total('duplicate_in_generation')} repeats, "
                f"{total('unfilled')} slots unfilled"
            )
            codes: dict[str, int] = {}
            for p in produced:
                for code, n in p.get("rejection_codes", {}).items():
                    codes[code] = codes.get(code, 0) + n
            if codes:
                print("Rejected because: " + ", ".join(f"{k} {v}" for k, v in sorted(codes.items())))
        temps = last["telemetry_after"].get("temperatures_c") or {}
        if temps:
            print(f"Hottest sensor: {max(temps.values()):.0f} C")
        ram = last["telemetry_after"].get("available_ram_mb")
        if ram is not None:
            print(f"Free RAM: {ram / 1024:.1f} GB")
    pauses = [r for r in records if r.get("kind") == "long_run_pause"]
    if pauses and not final and records[-1].get("kind") == "long_run_pause":
        print(f"Paused: {pauses[-1]['reason']}")
    if final:
        print(f"FINISHED. Test return {final['test']['net_return']:+.4f}, "
              f"{final['distinct_strategies_evaluated']} distinct strategies")
    return 0


def cmd_grid(args: argparse.Namespace) -> int:
    """Score every strategy the random generator can draw: a ceiling for that grid."""
    bars = synthetic_market(seed=args.seed, count=args.bars)
    splits = chronological_split(bars)
    limit = max_slow_window(splits)
    tester = DeterministicBacktester()
    weights = FitnessWeights()
    best: list[tuple[float, StrategySpec]] = []
    count = 0
    started = time.perf_counter()
    for fast in range(2, 13):
        for slow in range(fast + 2, 36):
            if slow > limit:
                continue
            for entry in (0, 5, 10, 20, 40, 80):
                for exit_ in (0, 5, 10, 20, 40, 80):
                    for position in (2_500, 5_000, 7_500, 10_000):
                        spec = StrategySpec(fast, slow, entry, exit_, position)
                        result = tester.run(splits.train, spec)
                        best.append((_fitness(spec, result, weights), spec))
                        count += 1
            best.sort(key=lambda item: (-item[0], item[1].strategy_id()))
            del best[10:]
        print(f"fast_window {fast} done, {count} strategies, {time.perf_counter() - started:.0f}s", flush=True)
    top_fitness, top = best[0]
    record = {
        "kind": "grid_ceiling",
        "seed": args.seed,
        "bars": args.bars,
        "market_hash": market_hash(bars),
        "grid": "RandomStrategyGenerator ranges",
        "strategies_scored": count,
        "top10_train": [{"strategy": s.mapping(), "fitness": f} for f, s in best],
        "best_validation": tester.run(splits.validation, top).summary(),
        "best_test": tester.run(splits.test, top).summary(),
        "elapsed_s": time.perf_counter() - started,
    }
    EvidenceLedger(Path(args.output)).append(record)
    print(f"Best train fitness in the grid: {top_fitness:.5f} ({top.mapping()})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="start or continue a run")
    run.add_argument("--arm", choices=("random", "ollama"), required=True)
    run.add_argument("--model", default="gemma3:1b")
    run.add_argument("--generations", type=int, required=True)
    run.add_argument("--output", required=True)
    run.add_argument("--seed", type=int, default=20260927)
    run.add_argument("--bars", type=int, default=360)
    run.add_argument("--population", type=int, default=24)
    run.add_argument("--elites", type=int, default=4)
    run.add_argument("--temperature", type=float, default=0.8)
    run.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    run.add_argument("--feedback", action="store_true",
                     help="tell the model why its previous proposal was rejected")
    run.add_argument("--replicate", type=int, default=0,
                     help="changes the proposal stream only; 0 matches v1")
    run.set_defaults(func=cmd_run)

    status = sub.add_parser("status", help="summarise a run")
    status.add_argument("ledger")
    status.set_defaults(func=cmd_status)

    grid = sub.add_parser("grid", help="score the whole random-generator grid once")
    grid.add_argument("--output", required=True)
    grid.add_argument("--seed", type=int, default=20260927)
    grid.add_argument("--bars", type=int, default=360)
    grid.set_defaults(func=cmd_grid)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
