# Every LLM panel experiment, in order of value. Safe to rerun: each step skips work already written.
# Calls go through `claude -p` on the logged-in Claude subscription only (experiments/llm/replay.py guard).
#   powershell -File experiments/llm/ablation.ps1          # run (several hours; progress in outputs/llm/ablation_run.log)
#   Get-Content outputs/llm/ablation_run.log -Wait    # watch it from another shell
#   python -m experiments.llm.ablation                     # rebuild outputs/llm/ablation.md at any time
$env:PYTHONPATH = "."
Set-Location (Split-Path $PSScriptRoot -Parent | Split-Path -Parent)
$log = "outputs/llm/ablation_run.log"
New-Item -ItemType Directory -Force outputs/llm | Out-Null
function step($what, [string[]]$cmd) {
    "=== $(Get-Date -Format s) $what" | Out-File -Append -Encoding utf8 $log
    python -m @cmd *>> $log
}
function panel($frame, $arms, $n) { step "$frame $arms n=$n" @("experiments.llm.panel", "--frame", $frame, "--arm", $arms, "--n", $n, "--workers", 10) }

# 1. the paper's three inputs, all 8 on/off mixes, every test decision
panel prob "full,generic,no_rt,rt_only,traits_only,crowd_only,traits_no_crowd,bare" 0
# 2. counterfactual probes, paired with full
panel prob "pgsi_shuffle" 0
panel prob "pgsi_0,pgsi_8,pgsi_20,crowd_x0.5,crowd_x2,crowd_x4,flip_last,sonnet" 300
# 3. splits inside each input, raw examples instead of crowd stats, a second sample
panel prob "crowd_stop,crowd_stake,pgsi_nolabel,rt_last,rt_summary,examples,rep2" 0
# 4. a bigger model playing the gambler
panel act "sonnet" 100
# 5. interventions no model was fit on (with / without a sentence describing them)
panel prob "int_delay,int_delay_none,int_banner,int_banner_none,int_popup,int_popup_none" 400
# 6. validation players: fits recalibration and an LLM+GRU blend
panel prob "val_full" 0
# 7. whole sessions, then the told-edge x real-edge matrix
step "closed loop" @("experiments.llm.ablation", "--closed", "--workers", 10)
step "edge matrix" @("experiments.llm.ablation", "--edge", "--workers", 10)
# 8. the biggest Claude model on the same 300 decisions as sonnet (model size ladder: haiku, sonnet, opus)
panel prob "opus" 300
# 9. rich persona prompts built from each player's real survey answers (issue #28)
panel prob "persona,persona_fluff,persona_shuffle,persona_chase,persona_risk" 0
panel act "persona,persona_fluff,persona_risk" 200
step "report" @("experiments.llm.ablation")
"=== $(Get-Date -Format s) all done" | Out-File -Append -Encoding utf8 $log
