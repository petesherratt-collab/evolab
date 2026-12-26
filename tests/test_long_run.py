from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from evolutionary_lab.evidence import EvidenceLedger, verify_ledger
from evolutionary_lab.long_run import (
    EXIT_OLLAMA_UNAVAILABLE,
    FEEDBACK_SENTENCES,
    feedback_sentence,
    LongRun,
    OllamaProposer,
    OllamaUnavailable,
    OperatorProposer,
    RunConfig,
    main,
)
from evolutionary_lab.types import StrategySpec


def payloads(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line)["payload"] for line in handle if line.strip()]


def generations(path: Path) -> list[list[tuple[str, float]]]:
    return [
        [(c["strategy_id"], c["fitness"]) for c in record["candidates"]]
        for record in payloads(path)
        if record["kind"] == "long_run_generation"
    ]


class StopAfter:
    def __init__(self, checks: int):
        self.remaining = checks

    def __call__(self) -> bool:
        self.remaining -= 1
        return self.remaining < 0


class FakeClient:
    """Stands in for Ollama: replays scripted replies, then valid fresh strategies."""

    def __init__(self, replies: list[object]):
        self.replies = list(replies)
        self.calls = 0
        self.bodies: list[dict] = []

    def generate(self, body: dict) -> dict:
        self.calls += 1
        self.bodies.append(body)
        if self.replies:
            reply = self.replies.pop(0)
            if isinstance(reply, Exception):
                raise reply
            return {"response": reply}
        n = self.calls
        return {"response": json.dumps({
            "fast_window": 2 + n % 15,
            "slow_window": 20 + n % 40,
            "entry_threshold_bps": n % 50,
            "exit_threshold_bps": (n * 7) % 50,
            "max_position_bps": 5000 + n % 5000,
        })}


def quiet(_line: str) -> None:
    pass


class LongRunTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_random(self, path: Path, generations: int, stop=lambda: False) -> int:
        config = RunConfig(arm="random", generations=generations, population=8, elite_count=2)
        return LongRun(config, EvidenceLedger(path), OperatorProposer(), stop_requested=stop, log=quiet).run()

    def test_random_arm_finishes_with_one_test_evaluation(self) -> None:
        path = self.dir / "random.jsonl"
        self.assertEqual(self.run_random(path, 5), 0)
        records = payloads(path)
        self.assertEqual(records[0]["kind"], "long_run_header")
        self.assertEqual(sum(r["kind"] == "long_run_generation" for r in records), 5)
        finals = [r for r in records if r["kind"] == "long_run_final"]
        self.assertEqual(len(finals), 1)
        self.assertIn("test", finals[0])
        self.assertTrue(verify_ledger(path)["valid"])
        # No generation record carries test-split results.
        for record in records:
            if record["kind"] == "long_run_generation":
                self.assertNotIn("test", record)

    def test_paused_and_continued_run_matches_uninterrupted_run(self) -> None:
        straight = self.dir / "straight.jsonl"
        paused = self.dir / "paused.jsonl"
        self.run_random(straight, 6)
        self.assertEqual(self.run_random(paused, 6, stop=StopAfter(2)), 0)
        self.assertEqual(payloads(paused)[-1]["kind"], "long_run_pause")
        self.run_random(paused, 6)
        self.assertEqual(generations(straight), generations(paused))
        final_a = [r for r in payloads(straight) if r["kind"] == "long_run_final"][0]
        final_b = [r for r in payloads(paused) if r["kind"] == "long_run_final"][0]
        self.assertEqual(final_a["champion_id"], final_b["champion_id"])
        self.assertTrue(verify_ledger(paused)["valid"])

    def test_finished_run_refuses_to_continue(self) -> None:
        path = self.dir / "done.jsonl"
        self.run_random(path, 2)
        with self.assertRaises(SystemExit):
            self.run_random(path, 2)

    def test_changed_settings_refuse_to_continue(self) -> None:
        path = self.dir / "changed.jsonl"
        self.run_random(path, 4, stop=StopAfter(0))
        config = RunConfig(arm="random", generations=4, population=10, elite_count=2)
        with self.assertRaises(SystemExit):
            LongRun(config, EvidenceLedger(path), OperatorProposer(), log=quiet).run()

    def ollama_run(self, path: Path, client: FakeClient, generations: int = 3) -> LongRun:
        config = RunConfig(arm="ollama", model="fake:1b", generations=generations, population=6, elite_count=2)
        proposer = OllamaProposer(client, config)  # type: ignore[arg-type]
        return LongRun(
            config, EvidenceLedger(path), proposer,
            model_identity={"name": "fake:1b", "digest": "abc"},
            log=quiet, ollama_wait_s=0, ollama_retry_s=0,
        )

    def test_model_rejections_are_counted_not_admitted(self) -> None:
        path = self.dir / "model.jsonl"
        too_long = json.dumps({"fast_window": 5, "slow_window": 500, "entry_threshold_bps": 0,
                               "exit_threshold_bps": 0, "max_position_bps": 10000})
        missing = json.dumps({"fast_window": 5})
        client = FakeClient(["not json", too_long, missing])
        self.assertEqual(self.ollama_run(path, client).run(), 0)
        records = payloads(path)
        gen1 = [r for r in records if r["kind"] == "long_run_generation"][1]["production"]
        self.assertEqual(gen1["invalid"], 3)
        self.assertEqual(gen1["rejection_codes"].get("SLOW_WINDOW_TOO_LONG_FOR_MARKET"), 1)
        self.assertEqual(gen1["accepted"], 4)
        self.assertEqual(gen1["unfilled"], 0)
        # The model sees training fitness only.
        prompt = client.bodies[0]["prompt"]
        self.assertIn("fitness", prompt)
        self.assertNotIn("validation", prompt)
        self.assertNotIn("test", prompt.lower())
        for record in records:
            if record["kind"] == "long_run_generation":
                for c in record["candidates"]:
                    self.assertLessEqual(c["strategy"]["slow_window"], records[0]["max_slow_window"])

    def test_model_is_shown_children_already_accepted_this_round(self) -> None:
        path = self.dir / "taken.jsonl"
        client = FakeClient([])
        self.ollama_run(path, client, generations=2).run()
        first, second = client.bodies[0]["prompt"], client.bodies[1]["prompt"]
        self.assertNotIn("Already proposed this round", first)
        self.assertIn("Already proposed this round", second)
        accepted_first = json.loads(FakeClient([]).generate({})["response"])
        self.assertIn(json.dumps(accepted_first), second)

    def test_ollama_outage_pauses_then_continues(self) -> None:
        path = self.dir / "outage.jsonl"
        client = FakeClient([OllamaUnavailable("connection refused")])
        self.assertEqual(self.ollama_run(path, client).run(), EXIT_OLLAMA_UNAVAILABLE)
        self.assertEqual(payloads(path)[-1]["kind"], "long_run_pause")
        self.assertEqual(self.ollama_run(path, client).run(), 0)
        kinds = [r["kind"] for r in payloads(path)]
        self.assertEqual(kinds.count("long_run_generation"), 3)
        self.assertEqual(kinds[-1], "long_run_final")
        self.assertTrue(verify_ledger(path)["valid"])

    def test_status_command_reads_a_run(self) -> None:
        path = self.dir / "status.jsonl"
        self.run_random(path, 3)
        self.assertEqual(main(["status", str(path)]), 0)


V1_PROMPT = """You propose trading strategies for a simulator.
A strategy is a JSON object with five integer fields:
- fast_window: at least 2
- slow_window: more than fast_window and at most {limit}
- entry_threshold_bps: 0 to 1000
- exit_threshold_bps: 0 to 1000
- max_position_bps: 0 to 10000

Higher fitness is better. The best strategies so far, with their fitness:
{elites}
{taken}
Propose one new strategy that you expect to have higher fitness.
It must differ from every strategy listed. Reply with the JSON object only."""


# Champion of a 6-generation random run (population 8) under the v1 code, taken before v2 changes.
V1_RANDOM_CHAMPION = "b4bf2176599ade67"

def spec_json(spec: StrategySpec) -> str:
    return json.dumps(spec.mapping())


class FeedbackAndReplicateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def runner(self, client: FakeClient, *, feedback: bool, population: int = 4, generations: int = 2,
               replicate: int = 0, name: str = "run.jsonl") -> LongRun:
        config = RunConfig(arm="ollama", model="fake:1b", generations=generations, population=population,
                           elite_count=2, feedback=feedback, replicate=replicate)
        proposer = OllamaProposer(client, config)  # type: ignore[arg-type]
        return LongRun(config, EvidenceLedger(self.dir / name), proposer,
                       model_identity={"name": "fake:1b", "digest": "abc"}, log=quiet,
                       ollama_wait_s=0, ollama_retry_s=0)

    def test_prompt_without_feedback_is_identical_to_v1(self) -> None:
        config = RunConfig(arm="ollama", model="m")
        runner = self.runner(FakeClient([]), feedback=False)
        ranked = runner.rank([StrategySpec(3, 11, 80, 10, 10000), StrategySpec(5, 20, 10, 10, 5000)])
        taken = [StrategySpec(4, 9, 0, 0, 2500)]
        proposer = OllamaProposer(FakeClient([]), config)  # type: ignore[arg-type]
        lines = "\n".join(json.dumps({**r.strategy.mapping(), "fitness": round(r.fitness, 6)}) for r in ranked)
        for given_taken in ([], taken):
            taken_text = ("\nAlready proposed this round, not yet scored (do not repeat these):\n"
                          + "\n".join(spec_json(t) for t in given_taken) + "\n") if given_taken else ""
            expected = V1_PROMPT.format(limit=69, elites=lines, taken=taken_text)
            self.assertEqual(proposer.prompt(ranked, 69, given_taken), expected)

    def test_feedback_follows_a_rejection_and_not_a_repeat(self) -> None:
        elite_a, elite_b = StrategySpec(3, 11, 80, 10, 10000), StrategySpec(5, 20, 10, 10, 5000)
        over_cap = {**StrategySpec(4, 9, 0, 0, 2500).mapping(), "max_position_bps": 20000}
        replies = [
            spec_json(elite_a),                 # 1: repeat of an elite -> no feedback next
            json.dumps(over_cap),               # 2: over the position cap -> feedback next
            "Sure! here you go",                # 3: not JSON -> feedback next, quoting the reply
            spec_json(StrategySpec(6, 30, 5, 5, 4000)),   # 4: accepted -> feedback cleared
            spec_json(StrategySpec(7, 31, 5, 5, 4000)),   # 5: accepted
        ]
        client = FakeClient(replies)
        runner = self.runner(client, feedback=True)
        ranked = runner.rank([elite_a, elite_b])
        import random as _random
        population, stats = runner.produce(ranked, _random.Random(1), set())
        prompts = [b["prompt"] for b in client.bodies]
        self.assertEqual(len(prompts), 5)
        self.assertNotIn("Your previous proposal was rejected", prompts[0])
        self.assertNotIn("Your previous proposal was rejected", prompts[1])  # after a repeat
        self.assertIn("Your previous proposal was rejected: " + json.dumps(over_cap), prompts[2])
        self.assertIn("Reason: max_position_bps must be between 0 and 10000.", prompts[2])
        self.assertIn("Your previous proposal was rejected: Sure! here you go", prompts[3])
        self.assertIn("Reason: the reply must be one JSON object and nothing else.", prompts[3])
        self.assertNotIn("Your previous proposal was rejected", prompts[4])  # after acceptance
        self.assertEqual(stats.feedback_given, 2)
        self.assertEqual(stats.accepted, 2)
        self.assertEqual(stats.invalid, 2)
        self.assertEqual(stats.duplicate_in_generation, 1)
        self.assertEqual(len(population), 4)

    def test_no_feedback_arm_never_sends_feedback(self) -> None:
        over_cap = {**StrategySpec(4, 9, 0, 0, 2500).mapping(), "max_position_bps": 20000}
        client = FakeClient([json.dumps(over_cap), "nonsense"])
        self.runner(client, feedback=False).run()
        self.assertTrue(client.bodies)
        for body in client.bodies:
            self.assertNotIn("Your previous proposal was rejected", body["prompt"])

    def test_admission_feedback_names_the_market_limit(self) -> None:
        self.assertEqual(feedback_sentence("SLOW_WINDOW_TOO_LONG_FOR_MARKET", 69),
                         "slow_window must be at most 69")
        self.assertEqual(feedback_sentence("fast_window_MUST_BE_INTEGER", 69),
                         "fast_window must be a whole number")
        self.assertEqual(feedback_sentence("SOMETHING_NEW", 69), FEEDBACK_SENTENCES["OTHER"])

    def test_feedback_is_recorded_and_fixed_for_resume(self) -> None:
        client = FakeClient([])
        runner = self.runner(client, feedback=True, generations=4, name="fb.jsonl")
        runner.stop_requested = StopAfter(0)
        runner.run()
        header = payloads(self.dir / "fb.jsonl")[0]
        self.assertTrue(header["feedback"])
        self.assertEqual(header["feedback_sentences"], FEEDBACK_SENTENCES)
        self.assertEqual(len(header["code_sha256"]), 64)
        with self.assertRaises(SystemExit):  # same file, feedback switched off
            self.runner(client, feedback=False, generations=4, name="fb.jsonl").run()
        self.assertEqual(self.runner(client, feedback=True, generations=4, name="fb.jsonl").run(), 0)

    def test_feedback_needs_the_model_arm(self) -> None:
        with self.assertRaises(ValueError):
            RunConfig(arm="random", feedback=True)

    def test_default_settings_keep_the_v1_frozen_config(self) -> None:
        frozen = RunConfig(arm="ollama", model="gemma3:4b", generations=400).frozen()
        self.assertNotIn("feedback", frozen)
        self.assertNotIn("replicate", frozen)
        frozen = RunConfig(arm="ollama", model="gemma3:4b", generations=400, feedback=True, replicate=1).frozen()
        self.assertEqual((frozen["feedback"], frozen["replicate"]), (True, 1))

    def test_replicate_changes_proposals_but_not_market_or_start(self) -> None:
        a, b = FakeClient([]), FakeClient([])
        self.runner(a, feedback=False, replicate=0, name="r0.jsonl").run()
        self.runner(b, feedback=False, replicate=1, name="r1.jsonl").run()
        ra, rb = payloads(self.dir / "r0.jsonl"), payloads(self.dir / "r1.jsonl")
        self.assertEqual(ra[0]["market_hash"], rb[0]["market_hash"])
        self.assertEqual(generations(self.dir / "r0.jsonl")[0], generations(self.dir / "r1.jsonl")[0])
        seeds_a = [x["options"]["seed"] for x in a.bodies]
        seeds_b = [x["options"]["seed"] for x in b.bodies]
        self.assertNotEqual(seeds_a, seeds_b)

    def test_replicate_zero_random_arm_matches_v1_fingerprint(self) -> None:
        path = self.dir / "v1.jsonl"
        config = RunConfig(arm="random", generations=6, population=8, elite_count=2)
        LongRun(config, EvidenceLedger(path), OperatorProposer(), log=quiet).run()
        self.assertEqual(generations(path)[-1][0][0], V1_RANDOM_CHAMPION)


if __name__ == "__main__":
    unittest.main()
