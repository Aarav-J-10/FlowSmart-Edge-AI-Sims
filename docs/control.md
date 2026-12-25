# How FlowSmart chooses a green

Suppose two queues each contain one vehicle. One arm is filling five times as fast as the other. Would you give the busy arm an extra eight seconds if the arrival estimate might be wrong?

In a [two-arm unit test](../tests/test_policies.py), the answer changes with the weight on a bad outcome. The first choice has a small advantage on average. The second sacrifices some average performance to reduce the largest predicted loss.

| Weight on tail cost | Green now | Next trial green | Mean model cost | Highest model cost |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 28 s | 8 s | 3.0982 | 3.6626 |
| 1 | 36 s | 8 s | 3.1095 | 3.4642 |

These are predictions for one invented decision. Neither row is a measured delay, a mass of CO₂ or evidence of an advantage across the experiment. In the test, arrivals are 0.5 and 0.1 vehicles/s, saturation is 1 vehicle/s on both arms, each vehicle carries one person and idles at 0.5 g CO₂/s, and both confidence readings are 0.6. Each arm has 100 free slots and a 20 s template green. There are no messages, emergency calls or crossing requests.

[Policy code](../flowsmart/policies.py) · [Simulation clock](../flowsmart/model.py) · [Network inputs](../configs/networks.json) · [Study plan](preregistration.md)

## What a controller can change

The simulator asks for one integer duration at the start of a green. A controller cannot change phase order, release a vehicle, set a lamp or omit clearance. Only the actuated policy can extend a running green. The common clock enforces 8–36 s per green, then 3 s amber and 1 s all-red, with no service during clearance.

For $n$ phases, the largest gap from the end of one green to the start of the next green for that same phase is

$$
4 + (n-1)(36+4).
$$

That gives 44 s at a two-phase signal and 124 s at a four-phase signal once cycling. The initial offset can add a separate start-up delay. The bound concerns a **chance to serve**. A blocked receiving link can still leave a vehicle in the queue through several cycles. It says nothing about the walking time or geometry needed to cross a real road safely.

## Comparisons

| Key | Rule at a decision |
| --- | --- |
| `recorded` | Repeat the reference template for this synthetic layout. |
| `fixed` | Repeat a selected fixed green vector and start offset. |
| `actuated` | After the minimum green, grant another second if the last detected queue or emergency call is more recent than the configured gap. End an extension if fewer than one downstream slot remains. |
| `pressure` | Allocate a larger share to phases with a positive upstream minus downstream queue differential. |
| `split` | Recalculate the next cycle's budget and divide it according to smoothed demand for green time. |
| `persistence` | Predict using the latest local arrival estimate. |
| `mpc` | Use a confidence-weighted average of current and past local arrival estimates. |
| `eco` | Add a cost for idling CO₂ to `mpc`. |
| `coordinated` | Add upstream discharge messages to `eco`. |
| `local` | Apply the risk objective to `eco` using only local rates. |
| `noeco` | Apply the risk objective and messages with the CO₂ weight set to zero. |
| `v8` | Combine the risk objective, messages and idling CO₂. |
| `selector` | Switch between fixed timing, pressure and V8 with a minimum dwell time. |

The four-phase template rounds 75% of the archived U/D/G/C greens to 26, 23, 36 and 26 seconds so it fits the common constraints. Reconstruct the published timings with the [archived Vijay code](../archive/flowsmart-sim/vijay/build_vijay.py). The new model has different capacity, demand, clearance and geometry. The comparison with `split` checks the idea of V3 under this model. The original controller remains in [run_vijay.py](../archive/flowsmart-sim/vijay/run_vijay.py).

### Pressure and re-splitting

For pressure, phase $i$ has queue $q_i$, saturation $\mu_i$ in vehicles/s, downstream capacity $C_i$ and free slots $f_i$. Its pressure is

$$
P_i = \mu_i \max(0,q_i-(C_i-f_i)) \;\mathbf{1}[f_i \ge 1].
$$

With base greens $b_j$ and gain $k$, request the nearest bounded integer to

$$
8 + \left(\sum_j b_j-8n\right)\frac{1+kP_i}{n+k\sum_jP_j}.
$$

A full receiving link gets the minimum. The additive constants stabilise empty intersections. This is a cyclic allocation using pressure, with no phase reordering. Classical results for unrestricted maximum-pressure selection cannot be assumed to apply.

For `split`, estimate departures since the previous cycle as the nonnegative part of the old queue plus estimated arrivals minus the new queue. Add the current queue to these departures, then divide by saturation to obtain seconds of service needed. Keep 70% of the previous service estimate and 30% of the new one. Multiply the sum of the estimates by $1.15k$ to set the green budget. Start every phase at 8 s, then give one second at a time to the eligible phase with the largest estimated need divided by current allocation plus 0.5. Stop at the feasible budget. This approximates discharge from snapshots, which can be misleading following a burst.

## Predictive control

### What the predictor knows

At the beginning of a phase, the local arrival estimate is derived from a rolling count. The smoother for phase $i$ updates once per decision. Given confidence $c_i$ between 0 and 1, the new reading gets weight $0.2+0.6c_i$. The first reading initializes the estimate. A peer-enabled controller averages its local estimate with a valid upstream discharge rate in equal parts. Unavailable messages leave the local value intact. The local smoother never incorporates a peer reading into its history.

An invalid local observation, a nonpositive saturation rate or zero confidence on every phase selects the static template. The next valid prediction starts a fresh rate history. The fallback counter counts calls, including one-second extension decisions. In the noise experiments, lag and message losses modify the input before it reaches the policy. A plausible but wrong reading can pass every check.

### What is searched

The search horizon is $H=40n$ seconds, 80 s or 160 s. The first green is one of 8, 14, 20, 28, 36 or its template length. The following green is 8, 36 or its template length. All other phases retain their template lengths. The trial repeats its cycle to the horizon. Only the first green is applied. The process starts again with fresh observations at the next phase.

There are at most 18 candidate plans and three scenarios, with at most four service windows per phase in this horizon. The code caches the timing windows alone. It never reuses a previous queue forecast or score. Ties favour the first green closest to the template, then the shorter first and second greens. The bounded enumeration controls work per decision. Real-time deadlines on embedded hardware remain untested.

### Queue accounting in a trial

Write $a$ for the estimated arrival rate and $q$ for the starting queue. During $r$ seconds of red, the queue grows to $q+ar$ and accumulates $qr+ar^2/2$ vehicle-seconds. During green the model has a fixed stock of free downstream slots $f$. At elapsed green time $u$ the queue is

$$
Q(u)=\max(0,q+au-\min(\mu u,f)).
$$

The integral of this piecewise linear curve is computed by splitting at a possible queue clearance or storage limit. At the end of a green of length $g$, subtract $\min(q+ag,\mu g,f)$ from free slots. Accumulate the unmet service opportunity $\max(0,\min(q+ag,\mu g)-f)$ as a spillback penalty. A vehicle can contribute to this penalty more than once. During red, assume slots refill at $\mu/n$ per second up to capacity. The simulator separately tracks actual discrete admissions and vehicle movements.

The controller uses a phase's main receiving link. It approximates turns, ignores future arrivals beyond its rate estimate and cannot know when a blockage will end. A downstream link can empty more slowly than the replenishment assumption suggests. When that happens, the predictor may choose a green that discharges very little.

### From quantities to a score

For phase $i$ let $A_i$ be total queue area in vehicle-seconds, $o_i$ mean occupancy, $e_i$ mean idle CO₂ rate divided by 1 g per vehicle-second, $p_i$ waiting pedestrian and cyclist requests, $m_i$ emergency calls, $d_i$ seconds until the first green, and $B_i$ unmet service opportunities. The cost in scenario $s$ is

$$
J_s=\frac{1}{nH}\sum_i
\left[(o_i+w_e e_i) A_i + (p_i+12 m_i)d_i + k H B_i\right].
$$

The score puts several quantities on a common numerical scale. Its weights are experimental choices. By default $w_e=1$ for environmental variants and zero elsewhere. The gain $k$ weights spillback. A crossing request or emergency call pays a cost until service starts. This term cannot guarantee a clear path for an ambulance. The occupancy term can give a loaded bus greater weight. If occupancy and idle rates are uniform across arms, the environmental term can change scores without changing their ordering. The predictor prices idling only. The experiment evaluates complete trips, including motion and external waiting.

### Risk and the limits of the scenarios

The deterministic policy scores the central forecast. The risk variants score that forecast with probability 0.5 and two opposite perturbations with probability 0.25 each. For $z=+1$ on the current phase and $z=-1$ on other phases, one perturbation uses

$$
q'_i=\max(0,q_i+z(1-c_i)(1+0.4q_i)),\qquad
a'_i=a_i[1+z(0.2+0.35(1-c_i))].
$$

The other perturbation reverses every sign. Even with a perfect detector, future demand can change. The probabilities and widths are stress assumptions. No observation set establishes coverage.

The selected plan minimises $\mathbb{E}[J]+\lambda \operatorname{CVaR}_{0.75}(J)$. Every scenario has probability at least 0.25, so the average cost in the worst quarter is exactly the largest of the three costs. At $\lambda=0$ the three-scenario mean still differs from the deterministic centre. The controller's internal tail score and the experiment's 95th percentile across paired runs answer different questions.

## Switching and failure modes

The selector starts with a static plan. Mean confidence below 0.45 requests fixed service. Otherwise, total estimated arrival-to-saturation ratios above 0.85 or fewer than three free slots on any phase request pressure. Other conditions request V8. It takes two consecutive requests and at least 48 s since the previous switch to change methods. An invalid observation overrides that dwell rule immediately. Switching is counted, with no separate hardware penalty applied.

The selector has no access to future results. A brief outage may leave it using the fixed plan after a detector recovers. No policy has a certificate of queue feasibility, and a favorable screen cannot establish road safety, field emissions savings or reliability in a new city.

## Check the implementation

From the repository root, run

```bash
python -m unittest discover -s tests -p test_policies.py -v
```

The tests cover exact queue integrals at 500 seeded parameter combinations, vehicle conservation, scheduling windows, fallback after sensor faults, pressure under blockage, gap-out, switch timing, reproducibility, and examples where risk, messages, emergency requests or emissions actually change a choice.

