# What already existed

A controller that changes its mind when the queue changes has a long history. The question here is narrower. On the same traffic demand, does adding a risk term and an idling weight to a short schedule search earn its cost? These are the sources used to decide how to test it.

### Traffic and measurement

- A. J. Mavani, H. B. Patel, P. M. Shah and H. R. Varia, [Saturation Flow Rate Measurement on a Four Arm Signalized Intersection of Ahmedabad City](https://www.ijert.org/research/saturation-flow-rate-measurement-on-a-four-arm-signalized-intersection-of-ahmedabad-city-IJERTV5IS030290.pdf), IJERT 5(3), March 2016, [DOI 10.17577/IJERTV5IS030290](https://doi.org/10.17577/IJERTV5IS030290). Table II and the site description give the 155 s plan, widths and observation window on 11 December 2014. Table IV reports the maximum saturation rates using IRC passenger-car equivalents. Table V gives substantially different totals under a different conversion. The calibration inherits that choice. Shah was omitted in the original dossier's short citation.
- P. Koonce and colleagues, [Traffic Signal Timing Manual](https://ops.fhwa.dot.gov/publications/fhwahop08024/doc_page.htm), FHWA-HOP-08-024, June 2008. [Chapter 5](https://ops.fhwa.dot.gov/publications/fhwahop08024/chapter5.htm) gives context for actuated operation and [Chapter 6](https://ops.fhwa.dot.gov/publications/fhwahop08024/chapter6.htm) for cycle, split and offset. This archived manual informs vocabulary and test designs only. Local engineering rules must govern a real junction.
- Eclipse SUMO contributors, online documentation, referenced with the pinned **1.29.0** installation. [Emission models](https://sumo.dlr.de/docs/Models/Emissions.html) identifies the HBEFA family. [Vehicle value retrieval](https://sumo.dlr.de/docs/TraCI/Vehicle_Value_Retrieval.html) specifies mass rates and the step-length multiplier. [Signals](https://sumo.dlr.de/docs/Simulation/Traffic_Lights.html) explains link indices and states. [San Pablo Dam calibration](https://sumo.dlr.de/docs/Tutorials/Calibration/San_Pablo_Dam.html) illustrates fitting simulation behaviour to observations. These living pages describe interfaces. No source here validates the proposed Indian vehicle mix.

### Control and coordination

- P. Varaiya, [Max pressure control of a network of signalized intersections](https://doi.org/10.1016/j.trc.2013.08.014), Transportation Research Part C 36, 177–195, 2013. Queue differences motivate the pressure benchmark. Fixed order, finite links and variable durations change the policy, so the paper's stability results do not carry over.
- S. Smith, G. Barlow, X.-F. Xie and Z. Rubinstein, [Smart Urban Signal Networks](https://publications.ri.cmu.edu/smart-urban-signal-networks-initial-application-of-the-surtrac-adaptive-traffic-signal-control-system), ICAPS, June 2013. SURTRAC is precedent for distributed scheduling and field evaluation. This project exchanges a much simpler upstream rate.
- A. Jamshidnejad, I. Papamichail, M. Papageorgiou and B. De Schutter, [Sustainable model-predictive control in urban traffic networks](https://doi.org/10.1109/TCST.2017.2699160), IEEE Transactions on Control Systems Technology 26(3), 813–827, 2018. The paper already considers a flow and emission trade-off in predictive control. The FlowSmart search uses a small discrete set of durations and explicit stress cases.

### Patent records checked

| Public record | Relevant idea | Implication |
|---|---|---|
| P. R. H. McConnell and P. F. Kavanagh, [Siren detector, US5710555A](https://patents.google.com/patent/US5710555A/en), 20 January 1998 | Audio detection and traffic signal pre-emption | A siren-based request is an established idea. This simulator receives a synthetic flag. |
| X.-F. Xie, S. F. Smith and G. J. Barlow, [Smart and scalable urban signal networks, US20140368358A1](https://patents.google.com/patent/US20140368358A1/en), 2014 | Rolling local schedules and exchange of expected outflows | Neither decentralisation nor exchanging discharge information establishes originality. |

This narrow search describes technical overlap. It cannot determine freedom to operate, eligibility for protection or the status of a filing by the project team. Check any project filing against an official receipt before mentioning it externally.
