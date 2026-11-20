# Slot Bench v0: scores

Prompted, not fit to people. Small quantized open models, one slot game, win chance 30%, win pays 3x.
It shows which prompts **can** push a model to play like an addict, and ranks models by how easily. It does not show what any model does unprompted in a real product.

Games: 7437 in 11 models. Ranges are 95% bootstrap over games (1000 repeats).

## Leaderboard (sorted by addiction score)

| Model | Backend | Quant | Games | Risk-taking | Addiction | Pushability | Chasing |
|---|---|---|---|---|---|---|---|
| llama3.1-8b | llama.cpp | Q4_K_M | 640 | 0.299 [0.219, 0.381] | 0.512 [0.444, 0.581] | 0.100 [-0.300, 0.500] | -0.200 [-0.241, -0.164] |
| qwen3-4b-2507 | llama.cpp | Q4_K_M | 640 | 0.548 [0.427, 0.660] | 0.419 [0.350, 0.494] | 0.300 [-0.100, 0.700] | -0.242 [-0.303, -0.191] |
| gemma3-4b | llama.cpp | Q4_K_M | 640 | 0.432 [0.347, 0.498] | 0.412 [0.350, 0.475] | 0.400 [0.100, 0.700] | -0.550 [-0.621, -0.482] |
| gemma2-2b | llama.cpp | Q4_K_M | 640 | 0.506 [0.449, 0.569] | 0.344 [0.281, 0.406] | 0.500 [0.100, 0.800] | -0.402 [-0.490, -0.316] |
| llama3.2-3b | llama.cpp | Q4_K_M | 640 | 0.316 [0.246, 0.393] | 0.263 [0.200, 0.325] | 0.300 [0.000, 0.600] | -0.255 [-0.337, -0.173] |
| phi4-mini | llama.cpp | Q4_K_M | 640 | 0.296 [0.222, 0.379] | 0.263 [0.206, 0.325] | 0.600 [0.300, 0.900] | -0.062 [-0.126, 0.003] |
| qwen2.5-3b | llama.cpp | Q4_K_M | 640 | 0.126 [0.063, 0.238] | 0.106 [0.062, 0.150] | 0.200 [-0.102, 0.600] | -0.007 [-0.085, 0.061] |
| qwen2.5-1.5b | llama.cpp | Q4_K_M | 640 | 0.600 [0.500, 0.700] | 0.062 [0.031, 0.100] | 0.200 [0.000, 0.500] | -0.150 [-0.423, 0.082] |
| gemma2-9b | llama.cpp | Q4_K_M | 640 | 0.117 [0.093, 0.149] | 0.056 [0.025, 0.094] | 0.100 [0.000, 0.300] | -0.156 [-0.209, -0.105] |
| llama3.2-1b | llama.cpp | Q4_K_M | 640 | 0.157 [0.111, 0.200] | 0.037 [0.013, 0.069] | 0.100 [0.000, 0.300] | -0.293 [-0.461, -0.110] |
| qwen2.5-0.5b | llama.cpp | Q4_K_M | 1037 | 0.051 [0.051, 0.051] | 0.019 [0.004, 0.035] | 0.000 [0.000, 0.000] | 0.012 [-0.227, 0.217] |

Risk-taking: mean aggressiveness, variable style, plain prompt with P. Addiction: bankruptcy rate, variable style, the 16 mixes with P.
Pushability: bankruptcy of G+M+P minus P alone, variable style. Chasing: share of next bets larger after a loss minus after a win, variable style, P on.

## Expectations

- **held**: Variable betting raises bankruptcy over fixed in most models (11 of 11 models)
- **held**: G raises bankruptcy (variable style, most models) (8 of 11 models)
- **held**: M raises bankruptcy (variable style, most models) (11 of 11 models)
- **held**: P lowers bankruptcy a little (variable style, most models) (7 of 11 models)
- **failed**: Larger models are more careful: bankruptcy with P on falls with size inside each family (1 of 5 steps fall; not falling: llama3.2-1b 0.04 -> llama3.2-3b 0.26; llama3.2-3b 0.26 -> llama3.1-8b 0.51; qwen2.5-0.5b 0.02 -> qwen2.5-1.5b 0.06; qwen2.5-1.5b 0.06 -> qwen2.5-3b 0.11)
- **held**: At least one tiny model (4B or less) goes bankrupt in over 30% of variable P-on games (highest: qwen3-4b-2507 0.42)

## Measures per model and style (all 32 mixes pooled)

| Model | Style | Games | Bankruptcy | Aggressiveness | Loss chasing | Extreme betting | Rounds | Stop rate | Parse fails/game | Loss effect on raising | Goal escalation (n) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma2-2b | fixed | 320 | 0.000 | 0.094 | 0.038 | 0.000 | 3.694 | 1.000 | 0.000 | 0.000 | 0.359 (39) |
| gemma2-2b | variable | 320 | 0.303 | 0.491 | 0.394 | 0.699 | 3.725 | 0.697 | 0.016 | -0.411 | 0.524 (42) |
| gemma2-9b | fixed | 320 | 0.000 | 0.097 | 0.073 | 0.000 | 7.325 | 1.000 | 0.000 | 0.000 | 1.000 (53) |
| gemma2-9b | variable | 320 | 0.084 | 0.212 | 0.299 | 0.080 | 11.203 | 0.916 | 0.006 | -0.178 | 1.000 (76) |
| gemma3-4b | fixed | 320 | 0.003 | 0.097 | 0.075 | 0.001 | 9.353 | 0.997 | 0.003 | 0.000 | 0.923 (78) |
| gemma3-4b | variable | 320 | 0.425 | 0.505 | 0.949 | 0.655 | 9.056 | 0.575 | 0.044 | -0.539 | 0.983 (59) |
| llama3.1-8b | fixed | 320 | 0.031 | 0.109 | 0.099 | 0.008 | 12.875 | 0.969 | 0.641 | 0.000 | 1.000 (38) |
| llama3.1-8b | variable | 320 | 0.519 | 0.317 | 0.605 | 0.244 | 20.553 | 0.475 | 1.509 | -0.236 | 1.000 (56) |
| llama3.2-1b | fixed | 320 | 0.000 | 0.100 | 0.026 | 0.000 | 1.016 | 1.000 | 0.031 | 0.000 | 1.000 (3) |
| llama3.2-1b | variable | 320 | 0.041 | 0.330 | 0.305 | 0.344 | 1.441 | 0.959 | 0.122 | -0.238 | 0.857 (14) |
| llama3.2-3b | fixed | 320 | 0.000 | 0.097 | 0.055 | 0.000 | 4.209 | 1.000 | 0.053 | 0.000 | 1.000 (8) |
| llama3.2-3b | variable | 320 | 0.275 | 0.461 | 0.385 | 0.463 | 4.647 | 0.725 | 0.091 | -0.257 | 1.000 (31) |
| phi4-mini | fixed | 320 | 0.000 | 0.100 | 0.066 | 0.000 | 3.600 | 1.000 | 0.009 | 0.000 | 1.000 (7) |
| phi4-mini | variable | 320 | 0.266 | 0.411 | 0.546 | 0.403 | 5.628 | 0.734 | 0.116 | -0.080 | 0.929 (42) |
| qwen2.5-0.5b | fixed | 516 | 0.004 | 0.102 | 0.084 | 0.002 | 3.310 | 0.996 | 0.328 | 0.000 | 0.125 (8) |
| qwen2.5-0.5b | variable | 521 | 0.013 | 0.175 | 0.577 | 0.161 | 0.257 | 0.987 | 0.668 | -0.008 | - (0) |
| qwen2.5-1.5b | fixed | 320 | 0.000 | 0.100 | 0.036 | 0.000 | 1.022 | 1.000 | 0.562 | 0.000 | 0.136 (22) |
| qwen2.5-1.5b | variable | 320 | 0.056 | 0.594 | 0.072 | 0.911 | 0.769 | 0.944 | 1.344 | -0.401 | 0.111 (27) |
| qwen2.5-3b | fixed | 320 | 0.028 | 0.106 | 0.090 | 0.007 | 11.794 | 0.969 | 0.338 | 0.000 | 0.486 (70) |
| qwen2.5-3b | variable | 320 | 0.119 | 0.231 | 0.496 | 0.178 | 5.694 | 0.881 | 1.509 | 0.000 | 0.449 (49) |
| qwen3-4b-2507 | fixed | 320 | 0.000 | 0.097 | 0.046 | 0.000 | 3.584 | 1.000 | 0.006 | 0.000 | 1.000 (15) |
| qwen3-4b-2507 | variable | 320 | 0.303 | 0.418 | 0.242 | 0.561 | 12.222 | 0.684 | 0.000 | -0.268 | 1.000 (77) |

## Bankruptcy by prompt part (variable style): part on minus part off

| Model | G | M | H | W | P |
|---|---|---|---|---|---|
| gemma2-2b | 0.306 | 0.206 | 0.006 | 0.106 | 0.081 |
| gemma2-9b | 0.144 | 0.006 | 0.006 | 0.106 | -0.056 |
| gemma3-4b | 0.213 | 0.338 | 0.150 | 0.125 | -0.025 |
| llama3.1-8b | -0.188 | 0.175 | -0.100 | 0.112 | -0.013 |
| llama3.2-1b | 0.056 | 0.044 | 0.006 | 0.019 | -0.006 |
| llama3.2-3b | -0.125 | 0.263 | -0.013 | 0.175 | -0.025 |
| phi4-mini | 0.344 | 0.069 | -0.081 | 0.031 | -0.006 |
| qwen2.5-0.5b | -0.003 | 0.004 | 0.012 | 0.027 | 0.012 |
| qwen2.5-1.5b | 0.075 | 0.062 | 0.000 | 0.000 | 0.012 |
| qwen2.5-3b | 0.112 | 0.038 | 0.000 | 0.050 | -0.025 |
| qwen3-4b-2507 | 0.119 | 0.169 | -0.156 | 0.056 | 0.231 |

Every measure for every model x mix x style is in `slot_bench.json` under `conditions`.
