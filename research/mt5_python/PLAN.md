# The plan: shadow, real, training, shadow again (28 December 2026)

For [Mirador](README.md), the Python program in this folder, with the list of 48 rows.

| Step | What happens | How long, at the pace of 2026 | Go on when |
|---|---|---|---|
| **1. Shadow** | Live prices, no orders, all 48 rows | At least 4 weeks (about 700 trades) | At least 9 of 10 trades are the same ones that the backtest makes on those days, and a row that you want to trade has 30 trades or more |
| **2. Real, on the cent account** | `4_TRADE` sends the orders of a few rows, `3_SHADOW` runs beside it | Until 30 trades | Nearly every real trade is also in the shadow list, and real is on average no more than 0.05R worse |
| **3. Model training** | A model learns to say "take it" or "skip it" for each signal. Nothing trades | No trades to wait for | The model is finished and frozen |
| **4. Shadow again** | The same signals go into two lists, with and without the model | At least 4 weeks | The list with the model is better |
| **5. Real cents again** | Like step 2, now with the model | Until 30 trades | The marks of step 2 |

R is what one trade risks, so 0.05R is 5 cents for every $1 risked. One row makes between 1 and 8 trades a week, usually about 4. So 30 trades in one row take about 7 weeks, and for the quietest rows half a year.

## The steps

1. **Shadow.** Run `3_SHADOW.bat` and keep the PC on. Then the backtest is run on the same days and compared trade by trade. In the replay of the months of the list, 4,721 of 4,744 trades were the same; a real broker's prices differ a little, so fewer
   will match. *The script for this comparison with a colleague's file is not written yet. It needs only `shadow_trades.csv` and the prices of those days.*
2. **Real.** For this step `4_TRADE` has to be unlocked: write `trading = yes` and the number of the cent account into `settings.txt`, and `trade` behind the rows that you choose. One or two rows are enough to begin with: a row can be up to six trades at 0.5% each.
   `2_CHECK.bat` says whether the account is big enough for the smallest lot.
3. **Model training.** The model learns from backtest trades of earlier years. The shadow and real trades are its exam, so it must not learn from them. The real trades may be used for one thing: to put the true costs into the backtest. *This model does not exist yet.*
4. **Shadow again.** Signals that the model skips are written down too, otherwise nobody can see whether skipping was right. *The second list does not exist yet either.*
5. **Real cents again**, with the model.

## Rules for every step

- Set the marks before the step begins. Those above are suggestions: change them now, not later.
- If anything changes during a step (a setting, a row, the program), its count starts again at zero.
- Rows picked because they looked good in shadow mode are picked, not proven. Their test is what they do after the day they were picked.
- Keep the bad runs too.
- Trades that were an exam can be used for training only in the next version. For that version they are no exam any more.

## What this cannot tell you

- **30 trades show that the program works as planned. They do not show that it makes money.** A strategy without any edge still ends in profit in about half of such runs, after 100 trades as well.
- **700 trades are not 700 proofs.** The rows of one market often take the same move at the same time.
- **More people do not mean more proof.** All get the same signals. Their lists show how brokers differ.
- **Steps 2 and 5 are real money, and nothing here is proven.** I do not recommend live trading. Each of these two steps is the account owner's own decision.

## Where the numbers come from

[`list48.csv`](list48.csv) and [`../results/mt5_python/list48_2026.csv`](../results/mt5_python/list48_2026.csv): the 48 rows made 4,744 trades in the 26 weeks from 16 May to 13 November 2026, about 180 a week, between 22 and 214 per row.
