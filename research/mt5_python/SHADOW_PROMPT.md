# Prompt: run Mirador in shadow mode

Copy everything in the box and send it. A colleague can follow it by hand, or paste it into an AI agent (Codex, Claude Code) on the PC with MT5.

```
PLEASE RUN MIRADOR IN SHADOW MODE ON YOUR PC

What it is
Mirador is a small Python program for Windows. It reads the gold and Bitcoin prices in
your MetaTrader 5 (MT5) and works out the trades of 48 strategies (market, time frame and
trailing stop). In shadow mode it sends no orders. It trades on paper only, so no money
is at risk and a demo account is enough.

What I need from you
A Windows 10 or 11 PC with MT5 that can stay on for at least four weeks, also on
weekends. That is around 700 trades on paper. Once a week you send me two small files.

You can do the steps yourself. Or paste this whole text into an AI agent on that PC, such
as Codex or Claude Code: it can do the steps marked "agent". Its rules are at the end.

Steps
1. (agent) Download this zip:
   https://raw.githubusercontent.com/mreyesllc89-creator/master/ce64fc5d0700e6241964534d3e6d6b3c6c830a58/research/mt5_python/Mirador_MT5.zip
   Its SHA-256 is f8a1b503167909b786eebc9875a9453b3056772422dc155a7ee0d181bfc4a201
2. (agent) Unpack it into a new folder, for example in Documents, and keep that folder.
   By hand: right-click the zip, Properties, tick "Unblock" if it is there, OK. Then
   right-click it again, "Extract All...".
3. (agent) Start 1_INSTALL.bat. It downloads about 30 MB and puts Python into that folder
   only.
4. (you) Open MT5 and log in to your account yourself. Leave the button "Algo Trading"
   off, unless another program of yours needs it.
5. (agent) Start 2_CHECK.bat. Near the end it must say "3_SHADOW: READY."
6. (you) Double-click 3_SHADOW.bat. Leave its window and MT5 open, and do not close the
   lid of a laptop.
7. (you) After a restart of the PC, for example for a Windows update, open MT5 and
   3_SHADOW.bat again. It goes on where it stopped.
8. (you) Once a week, send me these two files from the folder: shadow_trades.csv and
   shadow_summary.txt (and any with _2 or _3 in the name). There is no account number, no
   name and no password in them. The summary names your broker.

Good to know
- About 180 trades a week are normal, often several at the same moment. You see nothing of
  them in MT5, only in the window and in the two files.
- Please leave settings.txt as it is, so that all of us run the same thing.
- Please tell me if 2_CHECK shows a line with NOTE, for example about the clock of your
  MT5 or about weekend prices. Some trades can then be different.
- If something goes wrong, send me the message in the window and the newest file in the
  folder "logs".
- The strategies are not proven, and the program has never sent an order to a broker. This
  is a test and no advice to trade with real money.

Rules for the AI agent
- Shadow mode only. Never start 4_TRADE.bat. Leave "trading = no" in settings.txt.
- Never ask for, read or write down a password or an account number. Never start, close or
  log in to MT5, and change nothing in it.
- Change no file of the program. Install nothing else on this PC.
- If the SHA-256 of the zip is different, stop and say so.
- The .bat files wait for a key at the end. Start steps 3 and 5 in the program's folder
  like this:  cmd /c "1_INSTALL.bat < nul"  and  cmd /c "2_CHECK.bat < nul"
- If 2_CHECK does not find MT5 although it is open, your sandbox may hide it from you. Then
  ask the person to double-click 2_CHECK.bat and to tell you what it says.
- Let the person start 3_SHADOW.bat with a double-click, so that it goes on when you end.
- If a step fails, stop and show the whole message. Do not work around it.
- At the end show me the lines of 2_CHECK.bat, and ask the person whether the window of
  3_SHADOW says "SHADOW MODE: it sends no orders".
```

The program and what was tested: [`README.md`](README.md). What comes after shadow mode: [`PLAN.md`](PLAN.md).
