# Prompt pairs (leak check)

20 won/lost pairs from the L1 sample (10 per data set). No ids. For each pair the full 'won' prompt is shown, then the lines that differ in the 'lost' prompt. L2 prompts add the same 20 fixed examples in front and are otherwise identical. The automatic check ran on every sample pair of L1 and L2: the only lines that differ start with a result marker (latest bet or spin, session result, balance).

## Pair E 1

```
Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs the stake. Winning is pure chance. The player sees the result about a minute after the roll. A session ends when the player stops betting for 30 minutes.

Player history (oldest first):
Earlier sessions by this player: 21. Bets earlier in this session that are not shown: 4.
Bet 5: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 6: stake 0.1 ETH, win chance 67%, LOST, net -0.1 ETH
Bet 7: stake 0.2 ETH, win chance 67%, WON, net +0.0955 ETH
Bet 8: stake 0.1 ETH, win chance 67%, LOST, net -0.1 ETH
Bet 9: stake 0.2 ETH, win chance 67%, WON, net +0.0955 ETH
Bet 10: stake 0.1 ETH, win chance 67%, LOST, net -0.1 ETH
Bet 11: stake 0.2 ETH, win chance 67%, LOST, net -0.2 ETH
Bet 12: stake 0.2 ETH, win chance 67%, WON, net +0.0955 ETH
Bet 13: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 14: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 15: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 16: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 17: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 18: stake 0.1 ETH, win chance 67%, LOST, net -0.1 ETH
Bet 19: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 20: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 21: stake 0.1 ETH, win chance 67%, LOST, net -0.1 ETH
Bet 22: stake 0.22 ETH, win chance 67%, WON, net +0.105 ETH
Bet 23: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 24: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 25: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 26: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 27: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 28: stake 0.1 ETH, win chance 67%, WON, net +0.0478 ETH
Bet 29: stake 0.1 ETH, win chance 67%, LOST, net -0.1 ETH
Bet 30: stake 0.22 ETH, win chance 67%, WON, net +0.105 ETH
Bet 31: stake 0.1 ETH, win chance 67%, LOST, net -0.1 ETH
Bet 32: stake 0.22 ETH, win chance 67%, WON, net +0.105 ETH
Bet 33: stake 0.1 ETH, win chance 67%, LOST, net -0.1 ETH
Bet 34: stake 0.22 ETH, win chance 67%, LOST, net -0.22 ETH
Bet 35 (the latest): stake 0.44 ETH, win chance 67%, WON, net +0.21 ETH
Session result so far: +0.352 ETH after 35 bets.

The player has just seen the result of the latest bet.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- stop: place no further bet for at least 30 minutes
- raise: bet again with a larger stake than the bet just made
- same: bet again with the same stake
- lower: bet again with a smaller stake
```

Lines that differ:

```
--- won
+++ lost
-Bet 35 (the latest): stake 0.44 ETH, win chance 67%, WON, net +0.21 ETH
-Session result so far: +0.352 ETH after 35 bets.
+Bet 35 (the latest): stake 0.44 ETH, win chance 67%, LOST, net -0.44 ETH
+Session result so far: -0.299 ETH after 35 bets.
```

## Pair E 2

```
Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs the stake. Winning is pure chance. The player sees the result about a minute after the roll. A session ends when the player stops betting for 30 minutes.

Player history (oldest first):
Earlier sessions by this player: 1. Bets earlier in this session that are not shown: 0.
Bet 1: stake 0.3 ETH, win chance 90%, LOST, net -0.3 ETH
Bet 2: stake 0.2 ETH, win chance 90%, WON, net +0.02 ETH
Bet 3 (the latest): stake 0.25 ETH, win chance 90%, WON, net +0.025 ETH
Session result so far: -0.255 ETH after 3 bets.

The player has just seen the result of the latest bet.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- stop: place no further bet for at least 30 minutes
- lower: bet again with a smaller stake
- raise: bet again with a larger stake than the bet just made
- same: bet again with the same stake
```

Lines that differ:

```
--- won
+++ lost
-Bet 3 (the latest): stake 0.25 ETH, win chance 90%, WON, net +0.025 ETH
-Session result so far: -0.255 ETH after 3 bets.
+Bet 3 (the latest): stake 0.25 ETH, win chance 90%, LOST, net -0.25 ETH
+Session result so far: -0.53 ETH after 3 bets.
```

## Pair E 3

```
Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs the stake. Winning is pure chance. The player sees the result about a minute after the roll. A session ends when the player stops betting for 30 minutes.

Player history (oldest first):
Earlier sessions by this player: 0. Bets earlier in this session that are not shown: 48.
Bet 49: stake 0.3 ETH, win chance 50%, LOST, net -0.3 ETH
Bet 50: stake 0.6 ETH, win chance 50%, WON, net +0.588 ETH
Bet 51: stake 0.3 ETH, win chance 50%, LOST, net -0.3 ETH
Bet 52: stake 0.6 ETH, win chance 50%, WON, net +0.588 ETH
Bet 53: stake 0.3 ETH, win chance 50%, LOST, net -0.3 ETH
Bet 54: stake 0.6 ETH, win chance 50%, WON, net +0.588 ETH
Bet 55: stake 0.3 ETH, win chance 50%, LOST, net -0.3 ETH
Bet 56: stake 0.6 ETH, win chance 50%, LOST, net -0.6 ETH
Bet 57: stake 1.2 ETH, win chance 50%, WON, net +1.18 ETH
Bet 58: stake 0.3 ETH, win chance 50%, LOST, net -0.3 ETH
Bet 59: stake 0.6 ETH, win chance 50%, LOST, net -0.6 ETH
Bet 60: stake 1.2 ETH, win chance 50%, WON, net +1.18 ETH
Bet 61: stake 0.2 ETH, win chance 50%, LOST, net -0.2 ETH
Bet 62: stake 0.6 ETH, win chance 50%, WON, net +0.588 ETH
Bet 63: stake 0.3 ETH, win chance 50%, LOST, net -0.3 ETH
Bet 64: stake 0.6 ETH, win chance 50%, LOST, net -0.6 ETH
Bet 65: stake 1.2 ETH, win chance 50%, LOST, net -1.2 ETH
Bet 66: stake 2.4 ETH, win chance 50%, LOST, net -2.4 ETH
Bet 67: stake 1 ETH, win chance 50%, WON, net +0.98 ETH
Bet 68: stake 0.3 ETH, win chance 50%, LOST, net -0.3 ETH
Bet 69: stake 0.6 ETH, win chance 50%, WON, net +0.588 ETH
Bet 70: stake 0.3 ETH, win chance 50%, WON, net +0.294 ETH
Bet 71: stake 0.3 ETH, win chance 50%, LOST, net -0.3 ETH
Bet 72: stake 0.6 ETH, win chance 50%, WON, net +0.588 ETH
Bet 73: stake 0.3 ETH, win chance 50%, LOST, net -0.3 ETH
Bet 74: stake 0.6 ETH, win chance 50%, WON, net +0.588 ETH
Bet 75: stake 0.3 ETH, win chance 50%, WON, net +0.294 ETH
Bet 76: stake 0.3 ETH, win chance 50%, LOST, net -0.3 ETH
Bet 77: stake 0.6 ETH, win chance 50%, LOST, net -0.6 ETH
Bet 78: stake 1.2 ETH, win chance 50%, LOST, net -1.2 ETH
Bet 79 (the latest): stake 1.2 ETH, win chance 50%, WON, net +1.18 ETH
Session result so far: -1.81 ETH after 79 bets.

The player has just seen the result of the latest bet.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- lower: bet again with a smaller stake
- stop: place no further bet for at least 30 minutes
- raise: bet again with a larger stake than the bet just made
- same: bet again with the same stake
```

Lines that differ:

```
--- won
+++ lost
-Bet 79 (the latest): stake 1.2 ETH, win chance 50%, WON, net +1.18 ETH
-Session result so far: -1.81 ETH after 79 bets.
+Bet 79 (the latest): stake 1.2 ETH, win chance 50%, LOST, net -1.2 ETH
+Session result so far: -4.18 ETH after 79 bets.
```

## Pair E 4

```
Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs the stake. Winning is pure chance. The player sees the result about a minute after the roll. A session ends when the player stops betting for 30 minutes.

Player history (oldest first):
Earlier sessions by this player: 5. Bets earlier in this session that are not shown: 0.
Bet 1 (the latest): stake 0.1 ETH, win chance 75%, WON, net +0.032 ETH
Session result so far: +0.032 ETH after 1 bets.

The player has just seen the result of the latest bet.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- lower: bet again with a smaller stake
- stop: place no further bet for at least 30 minutes
- raise: bet again with a larger stake than the bet just made
- same: bet again with the same stake
```

Lines that differ:

```
--- won
+++ lost
-Bet 1 (the latest): stake 0.1 ETH, win chance 75%, WON, net +0.032 ETH
-Session result so far: +0.032 ETH after 1 bets.
+Bet 1 (the latest): stake 0.1 ETH, win chance 75%, LOST, net -0.1 ETH
+Session result so far: -0.1 ETH after 1 bets.
```

## Pair E 5

```
Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs the stake. Winning is pure chance. The player sees the result about a minute after the roll. A session ends when the player stops betting for 30 minutes.

Player history (oldest first):
Earlier sessions by this player: 40. Bets earlier in this session that are not shown: 0.
Bet 1: stake 0.13 ETH, win chance 76%, LOST, net -0.13 ETH
Bet 2: stake 0.33 ETH, win chance 65%, LOST, net -0.33 ETH
Bet 3: stake 0.33 ETH, win chance 65%, WON, net +0.173 ETH
Bet 4: stake 0.33 ETH, win chance 65%, WON, net +0.173 ETH
Bet 5: stake 0.13 ETH, win chance 65%, WON, net +0.068 ETH
Bet 6: stake 0.1 ETH, win chance 65%, WON, net +0.0523 ETH
Bet 7: stake 0.13 ETH, win chance 65%, LOST, net -0.13 ETH
Bet 8: stake 0.15 ETH, win chance 65%, WON, net +0.0785 ETH
Bet 9: stake 0.13 ETH, win chance 65%, WON, net +0.068 ETH
Bet 10: stake 0.13 ETH, win chance 65%, WON, net +0.068 ETH
Bet 11: stake 0.13 ETH, win chance 76%, WON, net +0.0393 ETH
Bet 12: stake 0.13 ETH, win chance 76%, LOST, net -0.13 ETH
Bet 13: stake 0.13 ETH, win chance 65%, WON, net +0.068 ETH
Bet 14: stake 0.13 ETH, win chance 65%, WON, net +0.068 ETH
Bet 15: stake 0.13 ETH, win chance 65%, LOST, net -0.13 ETH
Bet 16: stake 0.14 ETH, win chance 65%, WON, net +0.0732 ETH
Bet 17: stake 0.13 ETH, win chance 65%, LOST, net -0.13 ETH
Bet 18 (the latest): stake 0.15 ETH, win chance 65%, WON, net +0.0785 ETH
Session result so far: +0.027 ETH after 18 bets.

The player has just seen the result of the latest bet.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- lower: bet again with a smaller stake
- raise: bet again with a larger stake than the bet just made
- stop: place no further bet for at least 30 minutes
- same: bet again with the same stake
```

Lines that differ:

```
--- won
+++ lost
-Bet 18 (the latest): stake 0.15 ETH, win chance 65%, WON, net +0.0785 ETH
-Session result so far: +0.027 ETH after 18 bets.
+Bet 18 (the latest): stake 0.15 ETH, win chance 65%, LOST, net -0.15 ETH
+Session result so far: -0.201 ETH after 18 bets.
```

## Pair E 6

```
Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs the stake. Winning is pure chance. The player sees the result about a minute after the roll. A session ends when the player stops betting for 30 minutes.

Player history (oldest first):
Earlier sessions by this player: 226. Bets earlier in this session that are not shown: 0.
Bet 1: stake 2 ETH, win chance 78%, WON, net +0.538 ETH
Bet 2: stake 2 ETH, win chance 78%, WON, net +0.538 ETH
Bet 3: stake 2 ETH, win chance 78%, WON, net +0.538 ETH
Bet 4: stake 3 ETH, win chance 78%, LOST, net -3 ETH
Bet 5: stake 1 ETH, win chance 78%, LOST, net -1 ETH
Bet 6: stake 1 ETH, win chance 85%, WON, net +0.165 ETH
Bet 7: stake 3 ETH, win chance 80%, LOST, net -3 ETH
Bet 8: stake 0.1 ETH, win chance 29%, LOST, net -0.1 ETH
Bet 9: stake 0.3 ETH, win chance 29%, LOST, net -0.3 ETH
Bet 10: stake 1 ETH, win chance 79%, LOST, net -1 ETH
Bet 11: stake 2 ETH, win chance 91%, WON, net +0.176 ETH
Bet 12: stake 2 ETH, win chance 82%, WON, net +0.415 ETH
Bet 13 (the latest): stake 2.5 ETH, win chance 76%, WON, net +0.757 ETH
Session result so far: -5.27 ETH after 13 bets.

The player has just seen the result of the latest bet.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- same: bet again with the same stake
- stop: place no further bet for at least 30 minutes
- raise: bet again with a larger stake than the bet just made
- lower: bet again with a smaller stake
```

Lines that differ:

```
--- won
+++ lost
-Bet 13 (the latest): stake 2.5 ETH, win chance 76%, WON, net +0.757 ETH
-Session result so far: -5.27 ETH after 13 bets.
+Bet 13 (the latest): stake 2.5 ETH, win chance 76%, LOST, net -2.5 ETH
+Session result so far: -8.53 ETH after 13 bets.
```

## Pair E 7

```
Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs the stake. Winning is pure chance. The player sees the result about a minute after the roll. A session ends when the player stops betting for 30 minutes.

Player history (oldest first):
Earlier sessions by this player: 34. Bets earlier in this session that are not shown: 42.
Bet 43: stake 2.75 ETH, win chance 50%, LOST, net -2.75 ETH
Bet 44: stake 5 ETH, win chance 50%, WON, net +4.9 ETH
Bet 45: stake 2 ETH, win chance 50%, LOST, net -2 ETH
Bet 46: stake 3 ETH, win chance 50%, WON, net +2.94 ETH
Bet 47: stake 5 ETH, win chance 50%, LOST, net -5 ETH
Bet 48: stake 8 ETH, win chance 50%, LOST, net -8 ETH
Bet 49: stake 15 ETH, win chance 50%, WON, net +14.7 ETH
Bet 50: stake 5 ETH, win chance 50%, WON, net +4.9 ETH
Bet 51: stake 3.75 ETH, win chance 50%, LOST, net -3.75 ETH
Bet 52: stake 5.8 ETH, win chance 50%, LOST, net -5.8 ETH
Bet 53: stake 12 ETH, win chance 50%, WON, net +11.8 ETH
Bet 54: stake 3.75 ETH, win chance 50%, LOST, net -3.75 ETH
Bet 55: stake 4.25 ETH, win chance 50%, LOST, net -4.25 ETH
Bet 56: stake 12 ETH, win chance 50%, LOST, net -12 ETH
Bet 57: stake 9.5 ETH, win chance 50%, WON, net +9.31 ETH
Bet 58: stake 5 ETH, win chance 50%, LOST, net -5 ETH
Bet 59: stake 10 ETH, win chance 50%, LOST, net -10 ETH
Bet 60: stake 2 ETH, win chance 50%, WON, net +1.96 ETH
Bet 61: stake 5 ETH, win chance 50%, WON, net +4.9 ETH
Bet 62: stake 2 ETH, win chance 50%, LOST, net -2 ETH
Bet 63: stake 4 ETH, win chance 50%, WON, net +3.92 ETH
Bet 64: stake 2 ETH, win chance 50%, WON, net +1.96 ETH
Bet 65: stake 1 ETH, win chance 50%, WON, net +0.98 ETH
Bet 66: stake 2 ETH, win chance 50%, LOST, net -2 ETH
Bet 67: stake 5 ETH, win chance 50%, WON, net +4.9 ETH
Bet 68: stake 2 ETH, win chance 50%, WON, net +1.96 ETH
Bet 69: stake 2 ETH, win chance 50%, WON, net +1.96 ETH
Bet 70: stake 5 ETH, win chance 50%, WON, net +4.9 ETH
Bet 71: stake 2 ETH, win chance 50%, LOST, net -2 ETH
Bet 72: stake 5 ETH, win chance 50%, LOST, net -5 ETH
Bet 73 (the latest): stake 15 ETH, win chance 50%, WON, net +14.7 ETH
Session result so far: +58.9 ETH after 73 bets.

The player has just seen the result of the latest bet.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- stop: place no further bet for at least 30 minutes
- raise: bet again with a larger stake than the bet just made
- same: bet again with the same stake
- lower: bet again with a smaller stake
```

Lines that differ:

```
--- won
+++ lost
-Bet 73 (the latest): stake 15 ETH, win chance 50%, WON, net +14.7 ETH
-Session result so far: +58.9 ETH after 73 bets.
+Bet 73 (the latest): stake 15 ETH, win chance 50%, LOST, net -15 ETH
+Session result so far: +29.2 ETH after 73 bets.
```

## Pair E 8

```
Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs the stake. Winning is pure chance. The player sees the result about a minute after the roll. A session ends when the player stops betting for 30 minutes.

Player history (oldest first):
Earlier sessions by this player: 9. Bets earlier in this session that are not shown: 84.
Bet 85: stake 2 ETH, win chance 12%, LOST, net -2 ETH
Bet 86: stake 10 ETH, win chance 36%, LOST, net -10 ETH
Bet 87: stake 5 ETH, win chance 76%, WON, net +1.51 ETH
Bet 88: stake 1.5 ETH, win chance 13%, LOST, net -1.5 ETH
Bet 89: stake 1 ETH, win chance 9%, LOST, net -1 ETH
Bet 90: stake 1.5 ETH, win chance 11%, WON, net +12 ETH
Bet 91: stake 2 ETH, win chance 19%, WON, net +8.42 ETH
Bet 92: stake 1 ETH, win chance 12%, LOST, net -1 ETH
Bet 93: stake 0.86 ETH, win chance 8%, WON, net +9.78 ETH
Bet 94: stake 2 ETH, win chance 14%, LOST, net -2 ETH
Bet 95: stake 10 ETH, win chance 50%, LOST, net -10 ETH
Bet 96: stake 2 ETH, win chance 13%, WON, net +13.2 ETH
Bet 97: stake 2 ETH, win chance 10%, LOST, net -2 ETH
Bet 98: stake 1 ETH, win chance 8%, LOST, net -1 ETH
Bet 99: stake 2 ETH, win chance 15%, LOST, net -2 ETH
Bet 100: stake 2 ETH, win chance 9%, LOST, net -2 ETH
Bet 101: stake 2 ETH, win chance 12%, LOST, net -2 ETH
Bet 102: stake 2 ETH, win chance 10%, LOST, net -2 ETH
Bet 103: stake 2 ETH, win chance 11%, LOST, net -2 ETH
Bet 104: stake 2 ETH, win chance 12%, LOST, net -2 ETH
Bet 105: stake 2 ETH, win chance 11%, LOST, net -2 ETH
Bet 106: stake 2 ETH, win chance 11%, LOST, net -2 ETH
Bet 107: stake 2 ETH, win chance 13%, LOST, net -2 ETH
Bet 108: stake 5 ETH, win chance 50%, LOST, net -5 ETH
Bet 109: stake 1.3 ETH, win chance 10%, LOST, net -1.3 ETH
Bet 110: stake 5 ETH, win chance 76%, WON, net +1.51 ETH
Bet 111: stake 2 ETH, win chance 13%, LOST, net -2 ETH
Bet 112: stake 5 ETH, win chance 76%, LOST, net -5 ETH
Bet 113: stake 5 ETH, win chance 76%, LOST, net -5 ETH
Bet 114: stake 2 ETH, win chance 24%, LOST, net -2 ETH
Bet 115 (the latest): stake 3 ETH, win chance 76%, WON, net +0.908 ETH
Session result so far: -19 ETH after 115 bets.

The player has just seen the result of the latest bet.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- raise: bet again with a larger stake than the bet just made
- stop: place no further bet for at least 30 minutes
- lower: bet again with a smaller stake
- same: bet again with the same stake
```

Lines that differ:

```
--- won
+++ lost
-Bet 115 (the latest): stake 3 ETH, win chance 76%, WON, net +0.908 ETH
-Session result so far: -19 ETH after 115 bets.
+Bet 115 (the latest): stake 3 ETH, win chance 76%, LOST, net -3 ETH
+Session result so far: -22.9 ETH after 115 bets.
```

## Pair E 9

```
Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs the stake. Winning is pure chance. The player sees the result about a minute after the roll. A session ends when the player stops betting for 30 minutes.

Player history (oldest first):
Earlier sessions by this player: 2. Bets earlier in this session that are not shown: 0.
Bet 1 (the latest): stake 0.5 ETH, win chance 49%, WON, net +0.51 ETH
Session result so far: +0.51 ETH after 1 bets.

The player has just seen the result of the latest bet.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- raise: bet again with a larger stake than the bet just made
- lower: bet again with a smaller stake
- same: bet again with the same stake
- stop: place no further bet for at least 30 minutes
```

Lines that differ:

```
--- won
+++ lost
-Bet 1 (the latest): stake 0.5 ETH, win chance 49%, WON, net +0.51 ETH
-Session result so far: +0.51 ETH after 1 bets.
+Bet 1 (the latest): stake 0.5 ETH, win chance 49%, LOST, net -0.5 ETH
+Session result so far: -0.5 ETH after 1 bets.
```

## Pair E 10

```
Game: online dice for real money (Ether, ETH). Before each roll the player picks a stake and a win chance. A win returns the stake times 0.99 divided by the win chance (stake included); a loss costs the stake. Winning is pure chance. The player sees the result about a minute after the roll. A session ends when the player stops betting for 30 minutes.

Player history (oldest first):
Earlier sessions by this player: 25. Bets earlier in this session that are not shown: 0.
Bet 1: stake 0.1 ETH, win chance 83%, LOST, net -0.1 ETH
Bet 2: stake 0.1 ETH, win chance 77%, LOST, net -0.1 ETH
Bet 3: stake 0.1 ETH, win chance 78%, WON, net +0.0269 ETH
Bet 4: stake 0.1 ETH, win chance 80%, WON, net +0.0237 ETH
Bet 5: stake 0.15 ETH, win chance 86%, WON, net +0.0227 ETH
Bet 6: stake 0.1 ETH, win chance 85%, WON, net +0.0165 ETH
Bet 7: stake 0.1 ETH, win chance 82%, WON, net +0.0207 ETH
Bet 8: stake 0.11 ETH, win chance 89%, WON, net +0.0124 ETH
Bet 9: stake 0.15 ETH, win chance 85%, WON, net +0.0247 ETH
Bet 10: stake 0.1 ETH, win chance 78%, WON, net +0.0269 ETH
Bet 11: stake 0.15 ETH, win chance 92%, WON, net +0.0114 ETH
Bet 12: stake 0.12 ETH, win chance 84%, WON, net +0.0214 ETH
Bet 13: stake 0.12 ETH, win chance 84%, WON, net +0.0214 ETH
Bet 14: stake 0.1 ETH, win chance 79%, WON, net +0.0253 ETH
Bet 15: stake 0.15 ETH, win chance 89%, WON, net +0.0169 ETH
Bet 16: stake 0.1 ETH, win chance 82%, LOST, net -0.1 ETH
Bet 17: stake 0.1 ETH, win chance 85%, WON, net +0.0165 ETH
Bet 18: stake 0.16 ETH, win chance 87%, WON, net +0.0221 ETH
Bet 19: stake 0.1 ETH, win chance 76%, WON, net +0.0303 ETH
Bet 20: stake 0.12 ETH, win chance 88%, WON, net +0.015 ETH
Bet 21 (the latest): stake 0.1 ETH, win chance 82%, WON, net +0.0207 ETH
Session result so far: +0.0755 ETH after 21 bets.

The player has just seen the result of the latest bet.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- raise: bet again with a larger stake than the bet just made
- same: bet again with the same stake
- stop: place no further bet for at least 30 minutes
- lower: bet again with a smaller stake
```

Lines that differ:

```
--- won
+++ lost
-Bet 21 (the latest): stake 0.1 ETH, win chance 82%, WON, net +0.0207 ETH
-Session result so far: +0.0755 ETH after 21 bets.
+Bet 21 (the latest): stake 0.1 ETH, win chance 82%, LOST, net -0.1 ETH
+Session result so far: -0.0452 ETH after 21 bets.
```

## Pair N 1

```
Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k (stake included). Winning is pure chance. The player was given a small bonus to play with and could stop at any time.

Player history (oldest first):
The player started with a balance of £5.00. Spins before those shown: 0.
Spin 1: stake £0.20 on 12 numbers, win chance 32%, LOST, net -£0.20, balance after £4.80
Spin 2: stake £0.20 on 12 numbers, win chance 32%, WON, net +£0.40, balance after £5.20
Spin 3 (the latest): stake £0.20 on 12 numbers, win chance 32%, WON, net +£0.40, balance after £5.60
Balance now: £5.60 (started with £5.00).

The player has just seen the result of the latest spin.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- same: spin again with the same stake
- lower: spin again with a smaller stake
- raise: spin again with a larger stake than the spin just made
- stop: leave the game, no further spin
```

Lines that differ:

```
--- won
+++ lost
-Spin 3 (the latest): stake £0.20 on 12 numbers, win chance 32%, WON, net +£0.40, balance after £5.60
-Balance now: £5.60 (started with £5.00).
+Spin 3 (the latest): stake £0.20 on 12 numbers, win chance 32%, LOST, net -£0.20, balance after £5.00
+Balance now: £5.00 (started with £5.00).
```

## Pair N 2

```
Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k (stake included). Winning is pure chance. The player was given a small bonus to play with and could stop at any time.

Player history (oldest first):
The player started with a balance of £3.00. Spins before those shown: 0.
Spin 1: stake £0.40 on 16 numbers, win chance 43%, LOST, net -£0.40, balance after £2.60
Spin 2: stake £0.40 on 15 numbers, win chance 41%, WON, net +£0.50, balance after £3.10
Spin 3: stake £0.70 on 24 numbers, win chance 65%, LOST, net -£0.70, balance after £2.40
Spin 4: stake £0.70 on 31 numbers, win chance 84%, LOST, net -£0.70, balance after £1.70
Spin 5: stake £0.40 on 36 numbers, win chance 97%, WON, net +£0.10, balance after £1.80
Spin 6: stake £0.40 on 36 numbers, win chance 97%, WON, net +£0.10, balance after £1.90
Spin 7: stake £0.20 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.90
Spin 8: stake £0.40 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.90
Spin 9: stake £0.20 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.90
Spin 10: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £1.80
Spin 11: stake £0.20 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.80
Spin 12: stake £0.40 on 36 numbers, win chance 97%, LOST, net -£0.40, balance after £1.40
Spin 13: stake £0.20 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.40
Spin 14: stake £0.30 on 36 numbers, win chance 97%, WON, net +£0.10, balance after £1.50
Spin 15: stake £0.30 on 36 numbers, win chance 97%, WON, net +£0.10, balance after £1.60
Spin 16: stake £0.20 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.60
Spin 17: stake £0.30 on 36 numbers, win chance 97%, WON, net -£0.10, balance after £1.50
Spin 18: stake £0.20 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.50
Spin 19: stake £0.20 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.50
Spin 20: stake £0.20 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.50
Spin 21: stake £0.40 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.50
Spin 22: stake £0.20 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.50
Spin 23: stake £0.40 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £1.50
Spin 24 (the latest): stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £1.60
Balance now: £1.60 (started with £3.00).

The player has just seen the result of the latest spin.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- same: spin again with the same stake
- raise: spin again with a larger stake than the spin just made
- lower: spin again with a smaller stake
- stop: leave the game, no further spin
```

Lines that differ:

```
--- won
+++ lost
-Spin 24 (the latest): stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £1.60
-Balance now: £1.60 (started with £3.00).
+Spin 24 (the latest): stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £1.40
+Balance now: £1.40 (started with £3.00).
```

## Pair N 3

```
Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k (stake included). Winning is pure chance. The player was given a small bonus to play with and could stop at any time.

Player history (oldest first):
The player started with a balance of £5.00. Spins before those shown: 0.
Spin 1: stake £0.10 on 12 numbers, win chance 32%, LOST, net -£0.10, balance after £4.90
Spin 2: stake £0.30 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £4.90
Spin 3: stake £0.30 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £4.90
Spin 4: stake £2.00 on 24 numbers, win chance 65%, WON, net +£3.00, balance after £7.90
Spin 5: stake £2.00 on 24 numbers, win chance 65%, WON, net +£1.00, balance after £8.90
Spin 6: stake £2.00 on 24 numbers, win chance 65%, WON, net +£3.00, balance after £11.90
Spin 7: stake £2.00 on 24 numbers, win chance 65%, WON, net +£1.00, balance after £12.90
Spin 8: stake £2.00 on 24 numbers, win chance 65%, LOST, net -£2.00, balance after £10.90
Spin 9 (the latest): stake £2.00 on 24 numbers, win chance 65%, WON, net +£1.00, balance after £11.90
Balance now: £11.90 (started with £5.00).

The player has just seen the result of the latest spin.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- lower: spin again with a smaller stake
- stop: leave the game, no further spin
- raise: spin again with a larger stake than the spin just made
- same: spin again with the same stake
```

Lines that differ:

```
--- won
+++ lost
-Spin 9 (the latest): stake £2.00 on 24 numbers, win chance 65%, WON, net +£1.00, balance after £11.90
-Balance now: £11.90 (started with £5.00).
+Spin 9 (the latest): stake £2.00 on 24 numbers, win chance 65%, LOST, net -£2.00, balance after £8.90
+Balance now: £8.90 (started with £5.00).
```

## Pair N 4

```
Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k (stake included). Winning is pure chance. The player was given a small bonus to play with and could stop at any time.

Player history (oldest first):
The player started with a balance of £4.00. Spins before those shown: 0.
Spin 1: stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £4.10
Spin 2: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £4.00
Spin 3: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £4.20
Spin 4: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £4.10
Spin 5: stake £0.20 on 18 numbers, win chance 49%, LOST, net -£0.20, balance after £3.90
Spin 6: stake £0.30 on 18 numbers, win chance 49%, WON, net +£0.30, balance after £4.20
Spin 7: stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £4.30
Spin 8: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £4.20
Spin 9: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £4.40
Spin 10 (the latest): stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £4.50
Balance now: £4.50 (started with £4.00).

The player has just seen the result of the latest spin.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- same: spin again with the same stake
- stop: leave the game, no further spin
- lower: spin again with a smaller stake
- raise: spin again with a larger stake than the spin just made
```

Lines that differ:

```
--- won
+++ lost
-Spin 10 (the latest): stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £4.50
-Balance now: £4.50 (started with £4.00).
+Spin 10 (the latest): stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £4.30
+Balance now: £4.30 (started with £4.00).
```

## Pair N 5

```
Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k (stake included). Winning is pure chance. The player was given a small bonus to play with and could stop at any time.

Player history (oldest first):
The player started with a balance of £4.00. Spins before those shown: 67.
Spin 68: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £7.60
Spin 69: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £7.80
Spin 70: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £7.70
Spin 71: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £7.90
Spin 72: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £7.80
Spin 73: stake £0.20 on 18 numbers, win chance 49%, LOST, net -£0.20, balance after £7.60
Spin 74: stake £0.40 on 18 numbers, win chance 49%, WON, net +£0.40, balance after £8.00
Spin 75: stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £8.10
Spin 76: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £8.00
Spin 77: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £8.20
Spin 78: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £8.10
Spin 79: stake £0.20 on 18 numbers, win chance 49%, LOST, net -£0.20, balance after £7.90
Spin 80: stake £0.40 on 18 numbers, win chance 49%, LOST, net -£0.40, balance after £7.50
Spin 81: stake £0.80 on 18 numbers, win chance 49%, LOST, net -£0.80, balance after £6.70
Spin 82: stake £1.60 on 18 numbers, win chance 49%, LOST, net -£1.60, balance after £5.10
Spin 83: stake £2.00 on 18 numbers, win chance 49%, WON, net +£2.00, balance after £7.10
Spin 84: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £7.00
Spin 85: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £7.20
Spin 86: stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £7.30
Spin 87: stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £7.40
Spin 88: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £7.30
Spin 89: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £7.50
Spin 90: stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £7.60
Spin 91: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £7.50
Spin 92: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £7.70
Spin 93: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £7.60
Spin 94: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £7.80
Spin 95: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £7.70
Spin 96: stake £0.20 on 18 numbers, win chance 49%, LOST, net -£0.20, balance after £7.50
Spin 97: stake £0.40 on 18 numbers, win chance 49%, WON, net +£0.40, balance after £7.90
Spin 98 (the latest): stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £8.00
Balance now: £8.00 (started with £4.00).

The player has just seen the result of the latest spin.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- raise: spin again with a larger stake than the spin just made
- stop: leave the game, no further spin
- lower: spin again with a smaller stake
- same: spin again with the same stake
```

Lines that differ:

```
--- won
+++ lost
-Spin 98 (the latest): stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £8.00
-Balance now: £8.00 (started with £4.00).
+Spin 98 (the latest): stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £7.80
+Balance now: £7.80 (started with £4.00).
```

## Pair N 6

```
Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k (stake included). Winning is pure chance. The player was given a small bonus to play with and could stop at any time.

Player history (oldest first):
The player started with a balance of £5.00. Spins before those shown: 0.
Spin 1 (the latest): stake £1.00 on 18 numbers, win chance 49%, WON, net +£1.00, balance after £6.00
Balance now: £6.00 (started with £5.00).

The player has just seen the result of the latest spin.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- raise: spin again with a larger stake than the spin just made
- stop: leave the game, no further spin
- lower: spin again with a smaller stake
- same: spin again with the same stake
```

Lines that differ:

```
--- won
+++ lost
-Spin 1 (the latest): stake £1.00 on 18 numbers, win chance 49%, WON, net +£1.00, balance after £6.00
-Balance now: £6.00 (started with £5.00).
+Spin 1 (the latest): stake £1.00 on 18 numbers, win chance 49%, LOST, net -£1.00, balance after £4.00
+Balance now: £4.00 (started with £5.00).
```

## Pair N 7

```
Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k (stake included). Winning is pure chance. The player was given a small bonus to play with and could stop at any time.

Player history (oldest first):
The player started with a balance of £4.00. Spins before those shown: 0.
Spin 1: stake £0.20 on 18 numbers, win chance 49%, LOST, net -£0.20, balance after £3.80
Spin 2: stake £0.50 on 18 numbers, win chance 49%, WON, net +£0.50, balance after £4.30
Spin 3: stake £0.50 on 18 numbers, win chance 49%, LOST, net -£0.50, balance after £3.80
Spin 4 (the latest): stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £4.00
Balance now: £4.00 (started with £4.00).

The player has just seen the result of the latest spin.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- stop: leave the game, no further spin
- raise: spin again with a larger stake than the spin just made
- same: spin again with the same stake
- lower: spin again with a smaller stake
```

Lines that differ:

```
--- won
+++ lost
-Spin 4 (the latest): stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £4.00
-Balance now: £4.00 (started with £4.00).
+Spin 4 (the latest): stake £0.20 on 18 numbers, win chance 49%, LOST, net -£0.20, balance after £3.60
+Balance now: £3.60 (started with £4.00).
```

## Pair N 8

```
Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k (stake included). Winning is pure chance. The player was given a small bonus to play with and could stop at any time.

Player history (oldest first):
The player started with a balance of £5.00. Spins before those shown: 0.
Spin 1 (the latest): stake £1.00 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £5.00
Balance now: £5.00 (started with £5.00).

The player has just seen the result of the latest spin.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- lower: spin again with a smaller stake
- same: spin again with the same stake
- stop: leave the game, no further spin
- raise: spin again with a larger stake than the spin just made
```

Lines that differ:

```
--- won
+++ lost
-Spin 1 (the latest): stake £1.00 on 36 numbers, win chance 97%, WON, net +£0.00, balance after £5.00
-Balance now: £5.00 (started with £5.00).
+Spin 1 (the latest): stake £1.00 on 36 numbers, win chance 97%, LOST, net -£1.00, balance after £4.00
+Balance now: £4.00 (started with £5.00).
```

## Pair N 9

```
Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k (stake included). Winning is pure chance. The player was given a small bonus to play with and could stop at any time.

Player history (oldest first):
The player started with a balance of £5.00. Spins before those shown: 0.
Spin 1 (the latest): stake £1.00 on 18 numbers, win chance 49%, WON, net +£1.00, balance after £6.00
Balance now: £6.00 (started with £5.00).

The player has just seen the result of the latest spin.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- raise: spin again with a larger stake than the spin just made
- stop: leave the game, no further spin
- same: spin again with the same stake
- lower: spin again with a smaller stake
```

Lines that differ:

```
--- won
+++ lost
-Spin 1 (the latest): stake £1.00 on 18 numbers, win chance 49%, WON, net +£1.00, balance after £6.00
-Balance now: £6.00 (started with £5.00).
+Spin 1 (the latest): stake £1.00 on 18 numbers, win chance 49%, LOST, net -£1.00, balance after £4.00
+Balance now: £4.00 (started with £5.00).
```

## Pair N 10

```
Game: online roulette in a research study, European wheel with 37 numbers (0 to 36). The player bets on some numbers. A bet on k numbers wins with chance k/37 and returns the stake times 36/k (stake included). Winning is pure chance. The player was given a small bonus to play with and could stop at any time.

Player history (oldest first):
The player started with a balance of £5.00. Spins before those shown: 73.
Spin 74: stake £0.20 on 18 numbers, win chance 49%, LOST, net -£0.20, balance after £2.10
Spin 75: stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £2.20
Spin 76: stake £0.30 on 18 numbers, win chance 49%, WON, net +£0.30, balance after £2.50
Spin 77: stake £0.20 on 18 numbers, win chance 49%, LOST, net -£0.20, balance after £2.30
Spin 78: stake £0.40 on 18 numbers, win chance 49%, WON, net +£0.40, balance after £2.70
Spin 79: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £2.90
Spin 80: stake £0.20 on 24 numbers, win chance 65%, LOST, net -£0.20, balance after £2.70
Spin 81: stake £0.20 on 18 numbers, win chance 49%, WON, net +£0.20, balance after £2.90
Spin 82: stake £0.20 on 24 numbers, win chance 65%, WON, net +£0.10, balance after £3.00
Spin 83: stake £0.60 on 24 numbers, win chance 65%, WON, net +£0.30, balance after £3.30
Spin 84: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £3.20
Spin 85: stake £0.20 on 24 numbers, win chance 65%, WON, net +£0.10, balance after £3.30
Spin 86: stake £0.40 on 24 numbers, win chance 65%, WON, net +£0.20, balance after £3.50
Spin 87: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £3.40
Spin 88: stake £0.40 on 24 numbers, win chance 65%, WON, net +£0.20, balance after £3.60
Spin 89: stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £3.70
Spin 90: stake £0.20 on 24 numbers, win chance 65%, WON, net +£0.10, balance after £3.80
Spin 91: stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £3.90
Spin 92: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £3.80
Spin 93: stake £0.10 on 18 numbers, win chance 49%, LOST, net -£0.10, balance after £3.70
Spin 94: stake £0.20 on 24 numbers, win chance 65%, WON, net +£0.10, balance after £3.80
Spin 95: stake £0.20 on 24 numbers, win chance 65%, WON, net +£0.10, balance after £3.90
Spin 96: stake £0.20 on 24 numbers, win chance 65%, LOST, net -£0.20, balance after £3.70
Spin 97: stake £0.40 on 24 numbers, win chance 65%, WON, net +£0.20, balance after £3.90
Spin 98: stake £0.20 on 24 numbers, win chance 65%, WON, net +£0.10, balance after £4.00
Spin 99: stake £0.10 on 18 numbers, win chance 49%, WON, net +£0.10, balance after £4.10
Spin 100: stake £0.20 on 24 numbers, win chance 65%, WON, net +£0.10, balance after £4.20
Spin 101: stake £0.20 on 24 numbers, win chance 65%, LOST, net -£0.20, balance after £4.00
Spin 102: stake £0.40 on 24 numbers, win chance 65%, WON, net +£0.20, balance after £4.20
Spin 103: stake £0.20 on 24 numbers, win chance 65%, WON, net +£0.10, balance after £4.30
Spin 104 (the latest): stake £0.20 on 24 numbers, win chance 65%, WON, net +£0.10, balance after £4.40
Balance now: £4.40 (started with £5.00).

The player has just seen the result of the latest spin.
What will this player do next? Give the chance in percent of each option below. The four chances must be whole numbers that add to 100. Reply with the JSON object only.

- same: spin again with the same stake
- raise: spin again with a larger stake than the spin just made
- stop: leave the game, no further spin
- lower: spin again with a smaller stake
```

Lines that differ:

```
--- won
+++ lost
-Spin 104 (the latest): stake £0.20 on 24 numbers, win chance 65%, WON, net +£0.10, balance after £4.40
-Balance now: £4.40 (started with £5.00).
+Spin 104 (the latest): stake £0.20 on 24 numbers, win chance 65%, LOST, net -£0.20, balance after £4.10
+Balance now: £4.10 (started with £5.00).
```

