# Questions the team should be able to answer

Start with the replay. Pause on the corridor during a surge. Ask someone to choose which side gets more green. Explain the trade-off before revealing the rest of the run.

### What is the controller trying to do?

It chooses how long to serve the next permitted movement. A queue grows with arrivals and shrinks with departures. A vehicle cannot leave if the next road is full. The search compares a short list of possible greens, estimates the cost for people and exhaust, then commits only the first duration. Use the [worked example](control.md) to show why it can choose a longer green when a bad forecast matters more.

### How can two equal queues deserve different green times?

Five buses and five motorcycles occupy similar numbers of queue positions here, yet carry different assumed numbers of people. Arrival rates, emissions and available road space can differ too. Challenge the occupancy assumptions. Show what changing the bus share does in [the sensitivity table](../evidence/standard/sensitivity.csv).

### What does a matched comparison buy us?

On a given tape, every policy gets the same scheduled vehicles and routes. Traffic that accumulates later depends on the choices the controller makes. Count vehicles waiting to enter and follow the last trip out. If one system could keep vehicles outside the frame, a shorter queue might be a measurement trick.

### Why didn't V8 win?

It did win some comparisons. Against pressure it missed the 5% minimum. Actuation can change its mind every second after the minimum green, while the predictive controller plans at phase boundaries. The queue study also ignores acceleration. These are possible explanations, not isolated causes. A new test could let both policies revise service at the same frequency.

### What changes when we use SUMO?

The model now simulates acceleration, turns, lane use and individual trips. It uses a different junction and different demand. On the thirty follow-up tapes V8's CO₂ advantage over deterministic prediction was small. The first two samples gave the opposite answer. The additional actuation test reused follow-up inputs. Do not present the contrast as a new independent field trial.

### What would make you abandon the complicated policy?

If a simple controller matches or beats it on new sites with lower delay and lower computing cost, choose the simpler option. If emergency trips or vulnerable users suffer, first revise service rules. Show the blocked four-phase case on seed 452556. A low average alone cannot justify a rollout.

### Can we say it cleans the air?

We can describe estimated tailpipe mass in a specified model. A roadside monitor measures concentrations, which also depend on wind, dust, weather and other roads. Demonstrating reduced exposure needs a separate study. The [annual calculator](impact.md) cannot supply that evidence.

### What is original?

Pressure, actuation, prediction, siren sensing and neighbour communication have prior art. The contribution to defend here is a specific comparison, including the same input tapes, service limits, ablations and negative findings. Cite [the prior work](reading.md) and do not infer patent rights.

### What did we personally build or verify?

Each team member should identify their own work, contributors and AI assistance. Run the smoke test personally, reproduce one seed, explain one function line by line and independently check one table entry. Keep a dated record. Do not describe an automated check as a human endorsement.
