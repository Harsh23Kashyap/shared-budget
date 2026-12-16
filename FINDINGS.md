# Shared Budget — findings from the first frozen collection

## Registered comparison

The collection completed all 1,280 simulated learning runs: 64 seeds, four cost-estimation horizons and five methods. All runs used their full allowance of 150,000 plant transitions, for 192 million transitions in total. No run was restarted, removed or retuned after inspecting outcomes.

At the registered horizon100 endpoint, two-point estimation with common process noises beat the previous-cost one-point baseline in43of64paired seeds and lost in21. The median paired log10 cost difference was−0.01090177028, with descriptive95% paired-seed bootstrap interval[−0.01540583768,−0.00456284522]. Exponentiating that paired-log statistic gives a central cost ratio0.97521, about2.48% lower cost, with transformed interval[0.96515,0.98955]. This is the median paired-log statistic; the two group medians are separately reported below.

Median exact stationary evaluation costs at horizon100:

| Method | Median stationary cost | Stable endpoint controllers | Numerical terminations |
|---|---:|---:|---:|
| Paper-style one point | 0.979702 | 64/64 | 0 |
| One point with previous-cost baseline | 0.900997 | 64/64 | 0 |
| Two point with common process noises | 0.885193 | 64/64 | 0 |
| Two point with independent process noises | 0.884990 | 64/64 | 0 |
| Centralized-cost one-point reference | 0.991042 | 64/64 | 0 |

The stronger baseline matters: the candidate's advantage over the original paper-style estimator is larger than its advantage over the previous-cost baseline. Both queries of a two-point update were charged, so the two-point methods receive half as many policy updates at a fixed horizon.

## Noise coupling is not the useful improvement here

The independent-noise two-point control is slightly better at horizon100. Common-noise minus independent-noise median paired log10 difference is+0.00006808119, descriptive interval[+0.00000917025,+0.00014743689], with24common-noise wins and40losses. The effect is tiny and favorable to independent noise, not evidence that the simulator-only noise coupling improves the method. No field implementation is implied by the common-noise arm.

## Horizon tradeoff

The two-point common-noise arm has median stationary costs0.814600,0.840078,0.885193and0.895651at horizons25,50,100and300respectively. The corresponding previous-cost baseline medians are0.837345,0.864403,0.900997and1.011205. These were all registered conditions, not a selected optimal horizon. Shorter rollouts permit more updates under this transition budget. There is only one four-zone plant interpretation and one frozen step/radius choice; this is not a recommendation that shorter horizons always work better.

All endpoint controllers were stable and no numerical guard terminated a run. This is a simulated observation, not proof of safety, actuator feasibility, comfort constraint compliance or stability for every unsaved intermediate controller. The theoretical guarantees of the original paper are not established for these new estimator variants.

## Independent checks

- Plant fixtures: separate eigendecomposition and Kronecker covariance solutions, stationary moment recurrence and unrolled consensus passed before learning.
- Ten authored C++/NumPy update fixtures passed, maximum absolute difference1.92e-13. Numerical guard and overwrite refusal were checked separately.
- After collection, all1,280record hashes, budgets and saved checkpoint updates were checked.14,080recorded successful updates and1,792first actual noisy rollouts were independently replayed; maximum arithmetic difference3.98e-13. Intermediate unrecorded rollouts and all training randomness were not independently regenerated.
- A separate assessment checker reconstructed all15,360checkpoint costs from saved policies using a Kronecker covariance solve and expanded second-moment cost formula. Maximum cost difference1.42e-13. All20method/horizon means and medians and all16paired comparisons/bootstrap intervals matched.

## Scope

The experiment independently implements a physically consistent interpretation of the four-zone example in arXiv1912.09135v3. It is not author-code execution, a full journal-paper reproduction, or a real-building experiment. The paper's nonadjacent-resistance statement, figure3horizon discrepancy and differing training/evaluation initial temperatures remain documented. Process noise and the proposed evaluation trajectories are simulated. Offline exact cost uses the known plant only for evaluation; it does not guide training. Two-point estimation is standard and explicitly suggested in the paper's future work. No algorithmic novelty, global optimum or general policy-learning improvement is claimed.

The browser review application uses these saved policies, transition budgets, room trajectories and limits. Publication proof is recorded separately; a local application does not establish a verified deployment. No outreach has been sent.
