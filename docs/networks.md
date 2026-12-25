# Reading the four networks

![Directed links, external entries and queue detectors in all four synthetic layouts](../assets/networks.svg)

An arrow brings traffic to a signal. A number inside a signal identifies its node. Each arriving group, labelled P0 to P3, has its own queue. The amber bars mark where the model reads that queue. The drawings have no distance scale.

[Layout and rates](../configs/networks.json) · [Movement groups and conflicts](../configs/movements.json) · [Demand and sensor settings](../configs/scenarios.json) · [Simulation loop](../flowsmart/simulate.py)

## What the diagrams represent

| Layout | Signals | External streams | Queues | Question |
| --- | ---: | ---: | ---: | --- |
| `junction` | 1 | 2 | 2 | How quickly should green end when one stream empties? |
| `four_way` | 1 | 4 | 4 | How should four unequal approaches share a cycle? |
| `corridor` | 5 | 6 | 10 | Can a signal anticipate the traffic released by its upstream neighbour? |
| `grid` | 4 | 4 | 8 | What happens when turning traffic changes the downstream queue? |

The single-node layouts send everyone to an exit after service. The corridor carries P0 through nodes 0 to 4. Each P1 side stream has its own entry and exit. The grid carries P0 towards the right and P1 downwards. Nodes 1 and 2 can both send vehicles to node 3, into different queues.

In [the demand generator](../flowsmart/model.py), a regular vehicle draws a through, left or right label with probabilities 70%, 15% and 15%. Only the first movement on the grid can change its route based on the label. Both turns select the other outgoing group. For example, a vehicle entering node 0 on P0 continues to node 1 if it goes straight. Either turn sends it to node 2 on P1. If the chosen movement has no next node, the vehicle exits after one final travel leg. Other networks retain turn labels for the demand tape without modelling distinct turn paths.

An extra emergency vehicle starts at node 0 on P0 between seconds 100 and 179 inclusive. Its route follows P0 to the boundary. It uses the light commercial vehicle factors. Traffic generation and turn choices happen before the first signal decision, so every controller receives the same scheduled demand for a given tape.

## Capacity and geometry

Vectors follow phase order. Rates are vehicles per second per group. A group may stand for multiple illustrative lanes but always has one first-in, first-out queue.

| Layout | Illustrative lanes | Vehicle slots | Saturation during green | Base external arrival rate |
| --- | --- | --- | --- | --- |
| Junction | 2, 2 | 30, 26 | 1.00, 1.00 | 0.39, 0.28 |
| Four-way | 2, 3, 2, 2 | 32, 34, 28, 26 | 1.00, 1.35, 1.00, 0.90 | 0.15, 0.20, 0.17, 0.14 |
| Corridor | 2, 1 | 24, 20 | 1.00, 0.65 | 0.36, 0.17 |
| Grid | 2, 2 | 21, 21 | 1.00, 1.00 | 0.36, 0.29 |

The engine uses saturation and slot counts directly. Multiplying either by the lane labels would double-count capacity. Every vehicle consumes one slot regardless of size. The normalized node coordinates place the drawing only. Widths, physical lengths, lane changing, filtering by two-wheelers, overtaking and gap acceptance are outside this screen. The historical Vijay model has separate [geometry and calibration files](../archive/flowsmart-sim/vijay/).

## Movement exclusions and service

Only one group per node can receive green. In [the conflict matrices](../configs/movements.json), a one excludes simultaneous service of the row and column groups. Every off-diagonal entry is one. The diagonal means a group can operate as a single stream. Within-group path conflicts and pedestrian clearances have no geometric representation.

The [signal clock](../flowsmart/model.py) cycles through phase indices and always leaves four no-service seconds between greens. The protocol assigns three to amber and one to all-red. In the model these share the same inactive state. Pending walking and cycling requests assigned to a group clear on its next active tick, including while vehicle discharge is blocked. Crossing requests take no vehicle slots or walking time. These are measures of access to service, with no claim of a safe physical crossing.

## Where a vehicle can wait

1. **At the entry.** A scheduled vehicle waits outside a full queue until a slot becomes free. It keeps its original arrival time for delay and idle emissions. The detector cannot see that external line.
2. **At the signal.** Each green second adds the configured saturation rate to the group's service credit. The integer part gives available departures and any fractional part carries forward. Unused whole departures expire. A blocked head vehicle holds up every following vehicle in its group.
3. **On a link.** A vehicle leaving one group immediately reserves a downstream slot, then travels for 12 seconds. The reservation counts against storage before the vehicle joins the visible queue. A final exit costs the same 12 seconds without reserving another slot.

Before evaluating a decision, the simulator snapshots all queues. For each completed trip, elapsed time must equal waiting time plus 12 seconds per leg. A fully drained run must account for every planned departure, reach the expected leg count and leave no occupied slots or external backlog. End-of-window vehicles are retained through the drain period.

## What reaches a controller

All 24 queues across the four diagrams have a virtual detector. Its observation includes admitted queue length, oldest wait, mean occupancy, mean idle CO₂ rate, emergency and crossing calls, and arrivals over up to the last 15 seconds. These are synthetic readings. No measured camera range or recognition accuracy is implied.

Downstream space is the free slot count on the **same-phase** receiving link. A terminal approach reports 200 free virtual slots. A turning grid vehicle can still face a different receiving queue. The simulator checks its actual route at discharge. A peer message supplies the recent upstream release rate for transfers that retained their phase. Turning transfers are absent from that rate. An unavailable message leaves [the predictor](control.md) with its local rate.

| Sensor case | Information available |
| --- | --- |
| Ideal | Current snapshots, confidence 1 and all available peer messages. |
| Noisy | Up to 3 s lag, 12% node dropout probability, 25% peer loss probability per sampled group, confidence 0.62 when available. |
| Outage | The noisy settings plus complete loss from second 95 up to, but excluding, 185. |

The noise generator is keyed by tape seed, node and seven-second time block. Decisions in the same block reuse the same random draws. For a nonmissing noisy reading, multiply the arrival rate and queue count by $\max(0,0.88-0.18s+u)$, where $s$ is the two-wheeler share of the visible queue, zero for an empty queue, and $u$ is uniform from −0.2 to +0.2. Round the resulting queue length to an integer. Other available channels are lagged without this multiplier. During loss, local readings and confidence drop to zero, peer messages disappear, and the controller falls back to fixed timing. Sensor confidence is an assumed input, with no empirical probability calibration.

## Stress scenarios

The steady case draws one Bernoulli arrival per external stream per second using the base rate. A surge multiplies the last phase's entry rate by 2.3 from seconds 85 through 194. Reversal uses the reversed rate vector after second 149, scaled by 0.65 on P0 and 1.45 on the other groups. The wave case varies the rate sinusoidally with a 90 s period and 80% amplitude, alternating the sign between adjacent groups. The blocked case raises external rates by 32% and suspends vehicle service on P0 at the highest-numbered node from seconds 100 through 189. These choices test failure modes. Their frequencies have no interpretation as observed conditions in Ahmedabad.

