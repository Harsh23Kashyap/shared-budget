# Shared Budget — prospective simulation protocol

17 December 2026. Freeze this file and COHORT.json in git before implementing the scientific collector or inspecting any learning outcomes. This is an independent simulation informed by ZODPO, not the authors' released implementation or a field-building experiment. Standard two-point estimation and variance-reducing baselines are established techniques. The paper itself suggests two-point estimators as future work; no novelty claim.

## Question

At an equal maximum number of simulated plant transitions, does an antithetic two-point estimator using common process noises improve the final controller over a one-point estimator with a previous-cost baseline? Keep the unmodified paper-style one-point method, independent-noise two-point method, and centralized-cost one-point reference visible. A gain over a weak one-point comparator alone is insufficient for a broad improvement claim.

## Plant interpretation

Use only the four-zone 2x2 example from arXiv1912.09135v3, Section6.2 and Figure2. Edges in zero-based indexing: (0,1),(0,2),(1,3),(2,3). All zones share outside temperature30°C, target22°C, thermal capacitance200kJ/°C, outside and adjacent-wall resistance1°C/kW, external heat1kW, time step60seconds and disturbance SD2.5 before scaling sqrt(delta)/capacitance. Consequently A has diagonal0.1 and adjacent entries0.3, B=0.3I, affine drift9.3 per zone, and isotropic disturbance covariance0.009375I. Nonadjacent CONDUCTANCE is zero. The paper's statement that nonadjacent resistance is zero contradicts its reciprocal-resistance dynamics; this is an explicit physically consistent interpretation, not a literal reproduction.

Each local controller has two parameters: u_i=K_i*x_i+b_i. All start K=b=0. Every rollout starts x(0)=0, as GlobalCostEst specifies. At each step first evolve x(t) from x(t−1), then compute u(t) and c_i(t)=(x_i(t)−22)^2+0.01*u_i(t)^2. All updates use local states/costs only, except the explicitly labeled centralized-cost reference. No actuator saturation, temperature constraints, model identification, weather data, real deployment, unknown event support or alternative20-zone graph is claimed.

W has self weight0.5 and weight0.25 on each of two adjacent zones. Compute its TS-th power directly for SampleUSphere, which is algebraically the same finite repeated consensus, with TS=TJ. Sample local two-dimensional Gaussian vectors V_i and normalize D_i=V_i/sqrt(4*(W^TS*q)_i), q_i=||V_i||². Total parameter dimension8. Cost consensus follows mu(t)=((t−1)/t)*W*mu(t−1)+c(t)/t exactly. Smoothing radius0.5, step1e-4, clip Jhat_i=min(mu_i,1e6). No hyperparameter search or early stopping chosen from observed scores.

The paper's figure3 caption lists50/150/300, whereas its legend/body list50/100/300. Our horizons25/50/100/300 are prospectively selected, explicitly not a reproduction of either complete original plot. The affine simulation is also outside a literal homogeneous-theorem reproduction. Do not carry the original theorem's guarantees over to these new methods or practical parameter choices.

## Cohort, arms and budget

Use64 simulation seeds20261217 through20261280, with no removal of seeds or runs. Four horizons TJ=25,50,100,300 and five methods give1280 learning runs. Each method/seed/horizon has a maximum150000 plant transitions. Single-point methods get floor(150000/TJ) updates; two-point methods get floor(150000/(2*TJ)) updates. All listed horizons divide the budget exactly. Both antithetic rollouts are charged even when they share a simulated noise stream. Report realized transitions if a numerical failure stops a run; do not pretend unspent transitions were executed.

Arms:

1. paper_onepoint: gradient_i=(8/r)*Jhat_i(K+rD)*D_i, then K_i,b_i minus eta*gradient_i.
2. previous_baseline: gradient_i=(8/r)*(Jhat_i(K+rD)−previous_Jhat_i)*D_i. Previous clipped local cost starts zero and is updated after each step. It is independent of the newly sampled direction conditional on history. No extra rollout or model oracle is used. It is an established variance-reduction control, not original Algorithm1.
3. two_point_crn: gradient_i=(8/(2r))*(Jhat_i(K+rD)−Jhat_i(K−rD))*D_i. Both trajectories reset zero and use identical generated process noises within this update. This coupling is simulator access, not generally available in a physical building.
4. two_point_independent: same estimator but the minus rollout uses an independently seeded process-noise stream. This distinguishes antithetic policy perturbations from simulated noise coupling.
5. central_onepoint: same local policy structure, perturbation and single query as paper_onepoint, but gradient uses min(mean_i(mu_i),1e6). This assumes a centralized finite-rollout global cost signal and is an information-rich reference, not an equally decentralized method.

Use separate deterministic direction, plus-noise and minus-noise streams per seed, common across arms/horizons where their consumed prefixes match. Sharing a stream does not mean equal policy histories. The minus stream is unused for CRN; both rollouts still count. Record generator, compiler and standard library because C++ normal distributions need not be bit-identical across libraries. Preserve first outputs and seeds, not a cross-platform bitwise claim.

A numerical guard stops that run when any training state is nonfinite or exceeds absolute1e6°C; a zero/invalid normalization also stops it. This is a numerical termination, NOT a safety controller. Save the failure, current parameters and realized transition count. Do not restart that run or replace a failing method. Instability may occur before the guard; assess all saved policies offline. No model/eigenvalue/cost oracle may change training decisions.

Save initial and subsequent controller checkpoints at transition milestones0,15000,...,150000, and the final/failed controller. Save training local costs, estimated gradients, direction norms, peak state and selected trace inputs for independent replay. Retain first numerical failures. If the collector crashes, preserve complete records and do not silently restart. Any protocol amendment must precede newly scored work and preserve the first attempt.

## Offline assessment and primary comparison

For each saved affine controller, compute closed-loop F=A+0.3*diag(K) and drift g=9.3+0.3*b. Stability requires spectral radius strictly below1; use a declared numerical boundary1−1e-10 and separately retain radius/margin. F is symmetric for this plant. For stable controllers solve mean m=(I−F)^−1*g and covariance S=F*S*F'+0.009375I. Exact expected stationary local costs are (m_i−22)^2+S_ii+0.01*((K_i*m_i+b_i)^2+K_i²*S_ii). Average the four local costs. This is an information-rich known-model EVALUATION oracle only, never a training input. Validate independently with a Kronecker linear solve and authored finite-horizon moment recurrences before collection.

Primary condition: TJ100, full150000-transition endpoint. Primary difference: median across64 paired seeds of log10(capped_cost(two_point_crn))−log10(capped_cost(previous_baseline)). Lower favors the two-point estimator. Capped_cost=min(exact stationary cost,1e8); a numerically failed or unstable controller receives1e8. Always display failure counts, uncapped finite costs and the number capped alongside the primary estimate. The cap is an explicit operational scoring convention, not an estimate of unstable infinite cost. A favorable capped score cannot certify safety or general superiority.

Descriptive95% paired-seed bootstrap:20000 resamples, seed20261217, over the64 paired per-seed differences. Report mean/median differences, wins/ties/losses (absolute1e-12 on log differences), each method's stable/unstable/numerical-failure counts and all five arms across all four horizons. Never average only the successful subset without labeling it. Include full cost-vs-transition paths, actual plant transitions and scalar communication accounting. Each ordinary rollout transmits one scalar per directed graph edge per plant step (8directed edges); SampleUSphere adds one scalar per directed edge per TS consensus step for each update. Two-point methods run two cost rollouts but only one sphere consensus per update. Central-cost arm's global aggregation is separately flagged; no equal-network-cost claim.

Evaluation trajectories for the website, generated only after final assessment: initial30°C,600 one-minute steps, fixed independent noise seed900000+training_seed shared across all methods/horizons. They are separate saved simulation demonstrations, not training data or actual weather. Show unbounded controls and unstable/failure cases honestly, stop on the same numerical guard, and never draw nonexistent tails.

## Validation, application and publication

Before collecting outcomes, validate plant units/eigenvalues, affine stationary moments/cost against a separately implemented solver, consensus recurrence and one-update estimator arithmetic on authored fixtures. Freeze collector implementation after protocol and before first learning outcomes. After collection independently reconstruct every recorded update/checkpoint arithmetic and selected rollout fixtures; distinguish replay validation from independently retraining all1280 runs.

The practical app should let someone compare fixed-budget controllers, inspect four room temperatures and control effort, see stability/comfort limits and message costs, and export a source-bound review. Use actual saved outcomes, concise findings, meaningful finite visual explanation and clear simulation labels. No building-control or certified-safe product claim. Native application, phone200%text, keyboard, checksum/failure recovery and actual export checks precede publication. Preserve licenses/source attribution and private records. Publish from a separate curated snapshot and verify exact-headCI, actual artifact and all hosted runtime bodies. Draft outreach remains private/unsent, honoring the application-inquiry limitation. No Gmail or messaging.
