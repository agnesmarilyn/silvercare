# SilverCare scaling demo page: design

Status: draft for team review, 2026-12-13. Nothing is built.

Adds to `../superpowers/specs/2026-12-11-silvercare-poc-design.md`. It belongs to stage 3 and needs
stage 2 (login, Administrator role, database) first.

## Intent

Show, live in the presentation, that the site grows from one server instance to
two under load and shrinks back. The capstone grades scalability, and watching
it happen explains it better than a slide.

## Goals

- An administrator starts a test load from a page in the site.
- Azure's own autoscale rule adds the second instance and later removes it.
- The page shows, within seconds: instances running, CPU for each, which one
  answered, a CPU chart against the target and a log of events.

Not included: real visitor traffic, more than two instances, a button that
changes Azure, changing the server size from the page, a cluster map.

It fails if anyone who is not an administrator can start the load, if the page
claims something that did not happen, or if the paid plan or the load stays on
after the demo.

## The page

"Scaling demo", under the administrator screens, English only.

```text
Scaling demo                                                    Live
Test load (stops after 15 minutes)               [Off] [Low] [High]

Instances        | Instance A              | Instance B (new)
2 of 2 max       | CPU 58%, 61% of replies | CPU 49%, 39% of replies

Average CPU vs 70% target, last 15 minutes          (line chart)

10:02:10  Load set to High
10:03:05  Average CPU above 70%
10:09:40  Instance B started reporting (2 of 2)
```

The figures above are made up.

## How it works

```text
Admin browser --load requests--> App Service: instance A (and later B)
                                   |  each instance saves ID, CPU, time
                                   v
                                PostgreSQL <-- the page reads this every few seconds

Azure Monitor (plan CPU) --> autoscale rule --> adds or removes instance B
```

1. The page sends small requests that each use a fixed, short burst of CPU.
   Low stays under the target. High pushes one instance over 70%, and leaves
   two instances above 30%, so Azure does not remove the second one while the
   load is still running.
2. Each instance records its ID (`WEBSITE_INSTANCE_ID`), its CPU use and the
   time in a new table, `instance_status`, every few seconds. An instance with
   no record for 15 seconds is shown as gone.
3. The page works out the chart and the event log from those records and its
   own requests. "Answered by" comes from the instance ID on each load reply.
4. Azure's rule decides the scaling: minimum 1, maximum 2; average CPU above
   70% adds one, below 30% removes one.

## Changes to the app and Azure

| Part | Change |
|---|---|
| App | The page, its script, a load endpoint, a status endpoint, the per-instance reporter |
| Database | One table, `instance_status`; old rows are deleted |
| Web server | More than one worker, so the load does not freeze the rest of the site |
| Hosting | Session affinity off, so requests reach both instances |
| Terraform | A plan-size setting; an autoscale rule that exists only on S1 |
| Libraries, permissions | None beyond stage 2. The app gets no rights over Azure |

## Security

- The page and both endpoints are checked on the server for the Administrator
  role. Forms and load requests carry the forged-request token.
- The load endpoint does a fixed amount of work. A request cannot ask for more,
  and the number accepted at once is capped on the server.
- The load runs only while the page is open and stops after 15 minutes.
- Starting and stopping the load goes in the audit log.

## Running the demo

1. The day before, change the plan from B1 to S1 through a pull request and the
   pipeline. Autoscale does not run on B1.
2. Rehearse once and note how long scale out and scale in take.
3. In the presentation, start High early, then explain the design while Azure
   reacts.
4. Afterwards, change the plan back to B1 the same way.

## Cost

East Asia list prices, checked 2026-12-13: S1 is USD 0.095 an hour for each
instance, so USD 0.19 with two. Left on S1 for a month, one instance is about
USD 69, against about USD 15 for B1.

## Approaches considered

| Approach | Trade-off |
|---|---|
| **Load from the page, each instance reports to the database (chosen)** | Real autoscaling and a view that updates in seconds; needs S1 for the demo |
| One button that runs a heavy calculation on the server | Simpler, but shows no load balancing |
| A button that tells Azure to run two instances | Fast and works on B1, but is not autoscaling, and lets a public website change Azure |
| Read the figures from Azure Monitor | Official numbers, but minutes late, and the app needs read access to Azure |
| Azure Load Testing | Real traffic tool; extra service and cost, and not asked for |

## Not yet tested

Check these before building the whole page, with a small throwaway test:

- The student subscription can create an S1 plan in East Asia.
- An instance can read a CPU figure from inside App Service that roughly
  matches the figure Azure's rule uses. If it cannot, the page shows each
  instance's request rate and leaves CPU to the Azure portal.
- How long Azure takes to add and remove the instance. The expectation is 5 to
  10 minutes, which is a guess.

## Left to the builder

The size of each CPU burst and the request rates, how often instances report,
how long old rows are kept, the number of workers, and the chart drawing.

## Done when

On the live site, on S1: an administrator starts High, a second instance appears
on the page and answers requests, the load is stopped, and the page shows it
leave. A senior or signed-out visitor cannot open the page or call either
endpoint. The plan is back on B1.
