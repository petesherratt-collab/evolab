# Long run on the ProDesk: setup

Everything below is typed into a terminal on the ProDesk. You can do that at
the ProDesk itself or from your phone over Tailscale. Lines starting with `#`
are notes and don't need typing.

## 1. Log in from your phone (skip if this already works)

On the ProDesk, once:

```bash
sudo tailscale set --ssh
```

On the phone, install an SSH app (Termius works well and has a Ctrl key). Make
sure Tailscale is switched on, then connect to the ProDesk's Tailscale name
(as shown in the Tailscale app) with your normal Linux username.

## 2. Check Ollama and get the model

```bash
ollama list
ollama pull gemma3:1b
```

If `ollama list` says it can't connect, Ollama is only running inside Alpaca.
Start the system one with `sudo systemctl enable --now ollama`, or pass
Alpaca's address to the run with `--ollama-url` (Alpaca shows it in its
settings).

## 3. Get EvoLab and add the new files

```bash
cd ~
git clone https://github.com/petesherratt-collab/evolab.git   # skip if you already have it
```

Copy `evolab-long-run.zip` to the ProDesk. Either download it there from the
Claude chat, or download it on your phone and send it with the Tailscale app
(Share → Tailscale → ProDesk), then collect it with:

```bash
sudo tailscale file get ~/Downloads
```

Then unpack it into EvoLab:

```bash
cd ~/evolab
unzip -o ~/Downloads/evolab-long-run.zip
python3 -m unittest tests.test_long_run
```

The last line should end with `OK`.

## 4. Pilot: three generations to measure speed

```bash
sudo apt install tmux
cd ~/evolab
python3 -m evolutionary_lab.long_run run --arm ollama --model gemma3:1b \
  --generations 3 --output runs/pilot-ollama-1b.jsonl
```

Each line shows the seconds a generation took. Generations per day is 86,400
divided by that number. Pick the generation count for the real run from it
and write it into `LONG_RUN_V1_PLAN.md` before you start.

## 5. Start the long run inside tmux

tmux keeps the run going after you close the phone app.

```bash
tmux new -s evolab
cd ~/evolab
python3 -m evolutionary_lab.long_run run --arm ollama --model gemma3:1b \
  --generations 1800 --output runs/long-ollama-1b.jsonl
```

Replace 1800 with your number. Then leave tmux without stopping it: press
**Ctrl-b**, let go, then press **d**.

## 6. Day to day

```bash
cd ~/evolab
python3 -m evolutionary_lab.long_run status runs/long-ollama-1b.jsonl   # progress
tmux attach -t evolab                                                    # watch it live (Ctrl-b then d to leave)
touch runs/long-ollama-1b.jsonl.stop                                     # pause after this generation
```

To continue after a pause, a reboot or a crash, run exactly the same `run`
command again (inside tmux). It picks up where the ledger stopped. It refuses
to continue if the settings or the model digest have changed.

If Ollama stops answering, the run waits up to 30 minutes, then pauses
itself. Run the same command again once Ollama is back.

## 7. The comparison arms (minutes, not days)

```bash
python3 -m evolutionary_lab.long_run run --arm random \
  --generations 1800 --output runs/long-random.jsonl     # same generation count as the model run
python3 -m evolutionary_lab.long_run grid --output runs/grid-ceiling.jsonl
```

The grid scores all 42,768 strategies the random generator can draw (about
3.5 minutes on a fast machine, probably 5–10 on the ProDesk).
