Simulation Models Project
=========================
Requirements: Python 3.8 or newer (Tkinter is included with the python.org installer).
No external libraries.

Run the application:   python main.py
Run the tests:         python -m unittest test_simulation

Files
  main.py              Graphical user interface
  simulation.py        Distributions, random digits and the five simulation models
  test_simulation.py   Automated tests

How to use
  1. Choose a model from the top tabs.
  2. Enter the inputs. Values and probabilities are comma separated.
     Probabilities may be written as decimals (0.25) or fractions (1/3) and must sum to 1.
  3. For each distribution choose Equal or Different probabilities.
  4. (Optional) enter a random seed to repeat the same results.
  5. Press Run Simulation. See the three result tabs. Results can be exported to CSV.

Model assumptions
  Random digits: ranges start at 01 (or 001, 0001); all zeros means the highest number.
    If probabilities cannot be represented exactly (e.g. 1/3), 4 digits are used and
    range limits are rounded.
  Queues: first come, first served. The first customer arrives at time 0.
  Multi-server: an arrival takes the lowest-numbered idle server; if all are busy,
    it waits for the server that becomes free first.
  Inventory: (M, N) system with backorders. Review at the end of every N days,
    order = M - (ending inventory - backorder + quantity on order).
    An order with lead time L placed on day t arrives at the start of day t+L+1.
    Shortage cost is charged per backordered unit per day.
  Newspaper: profit = revenue - cost - lost profit + salvage.
  Event scheduling: Future Event List; at equal times departures come before arrivals.
