# From a traffic model to an environmental claim

Stop a bus for 30 seconds and stop a two-wheeler for 30 seconds. The stopped time is equal. Fuel use, passenger delay and emissions need not be. This is why the primary measure sums modelled tailpipe CO₂ over the whole trip.

## Three measurement boundaries

1. The [archive audit](archive.md) integrates the historical simulation settings. Vijay uses a one-hour departure window plus clearance. The peak-window figure includes the journeys that finish later.
2. The [Vijay check](vijay-check.md) uses SUMO trip outputs and new, short tapes. The emission model follows speed and acceleration. Keep the departure wait visible as a separate cost.
3. The fast [queue model](../flowsmart/simulate.py) uses exactly two zero-grade, zero-acceleration points per class, stationary and moving at 10 m/s. [The extraction program](../scripts/factors.py) runs a one-second cycle at each point with SUMO 1.29.0. [Rates](../configs/factors.json) are mg/s. Each served movement earns 12 s of moving mass plus idle mass for every second queued, including upstream admission. Divide by 1,000 for grams and 1,000,000 for kilograms. A leg is booked when it leaves the queue. Incomplete runs undercount mass and are invalid. Because route lengths are fixed, the difference in total mass for a matched pair comes entirely from idling in this model. This mechanically favours stopping-time improvements and misses acceleration transients.

The five historical vehicle classes are proxies. The CNG car mapping for autorickshaws, European factors and a fleet drawn from assumed weights are sources of model uncertainty. A zero-tailpipe EV scenario omits generation and manufacturing. The [sensitivity study](../evidence/standard/sensitivity.csv) changes electric and bus shares, objective weights and risk settings. Within each cell it keeps traffic times, routing and the RNG stream fixed. The scenarios are stress tests. No local fleet proportions were measured.

PMx is exhaust mass. It cannot establish inhaled dose or a change in ambient PM₂.₅. Weather, brake and tyre wear, dust, background pollution, adjoining roads and who spends time near them all matter. A future, reviewed study should predefine upwind and downwind monitors, calibration, matched control locations, meteorology, traffic composition, missing-day rules and exposure windows. Until then, claims about health benefits or the distribution of exposure remain pending.

## Why annual savings are conditional

[Run the calculator](../scripts/scenarios.py) with `python scripts/scenarios.py`. It writes [six cases](../evidence/legacy/annual-scenarios.csv) from the historic V3 absolute differences alone. It multiplies kg per departure window by windows per day, operating days, adoption, uptime, seasonal applicability and one minus rebound, then converts kg to tonnes. It assumes independent windows with no carry-over queue. A daily sequence of congested hours may violate that assumption.

The dossier example uses four similar windows on 300 days at full uptake and zero rebound. Neither the number of applicable hours nor the strength of the remaining factors has been measured. The other cases deliberately reduce applicability. They are conditional scenarios, with no probabilities. The separate Delhi arithmetic uses an unverified 14 t CO₂e idling baseline, the archive's two-phase idling CO₂ reductions and a 20% rebound. It cannot be added to Vijay or reported as avoided emissions. Multiplying rounded savings across dozens of sites hides both rounding and site differences.

## Cost and what would change the decision

The same script accepts six named inputs in one currency. Supply `--equipment`, `--installation`, `--service-year`, `--watts`, `--price-kwh` and `--replacements` together. The five-year calculation is undiscounted. It adds up-front costs, replacements, five annual services and 43,800 h of electrical consumption at the stated power and tariff. It assumes continuous operation. Collect dated quotes, power logs, enclosure life and maintenance records before attributing an actual price to the system. The source's ₹5.6 lakh figure is an unsupported projection. The proposed research budget has a different scope.
