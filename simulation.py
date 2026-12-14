import random
from fractions import Fraction


class InputError(ValueError):
    pass


def parse_probability(text):
    try:
        p = Fraction(str(text).strip())
    except (ValueError, ZeroDivisionError):
        raise InputError(f"Invalid probability: '{text}'")
    if p < 0 or p > 1:
        raise InputError(f"Probability must be between 0 and 1: '{text}'")
    return p


class Distribution:

    def __init__(self, name, values, probabilities=None):
        self.name = name
        self.values = list(values)
        if not self.values:
            raise InputError(f"{name}: enter at least one value.")
        if len(set(self.values)) != len(self.values):
            raise InputError(f"{name}: values must not be repeated.")
        if probabilities is None:
            probs = [Fraction(1, len(self.values))] * len(self.values)
        else:
            probs = [parse_probability(p) for p in probabilities]
            if len(probs) != len(self.values):
                raise InputError(f"{name}: {len(self.values)} values but {len(probs)} probabilities.")
            total = sum(probs)
            if abs(total - 1) > Fraction(1, 10**9):
                raise InputError(f"{name}: probabilities must sum to 1 (current sum = {float(total):.6g}).")
        self.probs = probs
        self.cumulative = []
        running = Fraction(0)
        for p in probs:
            running += p
            self.cumulative.append(running)
        self.cumulative[-1] = Fraction(1)
        self._assign_digits()

    def _assign_digits(self):
        for d in (2, 3, 4):
            if all((c * 10**d).denominator == 1 for c in self.cumulative):
                break
        else:
            d = 4
        while True:
            n = 10**d
            bounds = [round(c * n) for c in self.cumulative]
            widths = [b - a for a, b in zip([0] + bounds[:-1], bounds)]
            if all(w > 0 or p == 0 for w, p in zip(widths, self.probs)):
                break
            d += 1
            if d > 9:
                raise InputError(f"{self.name}: a probability is too small.")
        self.digits, self.size, self.bounds = d, n, bounds

    def format_digits(self, r):
        return str(r % self.size).zfill(self.digits)

    def lookup(self, r):
        for value, bound in zip(self.values, self.bounds):
            if r <= bound:
                return value
        raise ValueError("random number out of range")

    def draw(self, rng):
        r = rng.randint(1, self.size)
        return self.format_digits(r), self.lookup(r)

    def mean(self):
        return float(sum(v * p for v, p in zip(self.values, self.probs)))

    def table(self):
        rows, low = [], 1
        for v, p, c, high in zip(self.values, self.probs, self.cumulative, self.bounds):
            span = f"{self.format_digits(low)} - {self.format_digits(high)}" if high >= low else "-"
            rows.append([v, f"{float(p):.4f}", f"{float(c):.4f}", span])
            low = high + 1
        return (self.name, ["Value", "Probability", "Cumulative", "Random Digits"], rows)


class Result:
    def __init__(self, distributions, columns, rows, measures):
        self.distribution_tables = [d.table() for d in distributions]
        self.columns = columns
        self.rows = rows
        self.measures = measures


def _ratio(a, b):
    return a / b if b else 0.0


def _positive(name, value, maximum=100000):
    if value < 1 or value > maximum:
        raise InputError(f"{name} must be between 1 and {maximum}.")


def _non_negative(name, value):
    if value < 0:
        raise InputError(f"{name} cannot be negative.")


def _check_times(dist, name):
    if any(v < 0 for v in dist.values):
        raise InputError(f"{name}: values cannot be negative.")


def multi_server(n, interarrival, services, seed=None):
    _positive("Number of customers", n)
    _positive("Number of servers", len(services), 10)
    _check_times(interarrival, "Interarrival time")
    for s in services:
        _check_times(s, "Service time")
    rng = random.Random(seed)
    k = len(services)
    free_at, busy, served = [0] * k, [0] * k, [0] * k
    arrival = 0
    records = []
    for i in range(1, n + 1):
        if i == 1:
            rd_a, iat = "-", 0
        else:
            rd_a, iat = interarrival.draw(rng)
        arrival += iat
        idle = [j for j in range(k) if free_at[j] <= arrival]
        j = idle[0] if idle else min(range(k), key=lambda x: (free_at[x], x))
        rd_s, st = services[j].draw(rng)
        begin = max(arrival, free_at[j])
        end = begin + st
        idle_time = begin - free_at[j]
        free_at[j] = end
        busy[j] += st
        served[j] += 1
        records.append(dict(i=i, rd_a=rd_a, iat=iat, arrival=arrival, server=j, rd_s=rd_s,
                            st=st, begin=begin, wait=begin - arrival, end=end,
                            system=end - arrival, idle=idle_time))
    return records, free_at, busy, served


def _queue_measures(records, interarrival):
    n = len(records)
    waits = [r["wait"] for r in records]
    waiting = [w for w in waits if w > 0]
    return [
        ("Average waiting time in queue", sum(waits) / n),
        ("Probability a customer waits", len(waiting) / n),
        ("Average waiting time of those who wait", _ratio(sum(waiting), len(waiting))),
        ("Maximum waiting time", max(waits)),
        ("Average time between arrivals", _ratio(sum(r["iat"] for r in records), n - 1)),
        ("Expected time between arrivals", interarrival.mean()),
        ("Average service time", sum(r["st"] for r in records) / n),
        ("Average time in system", sum(r["system"] for r in records) / n),
    ]


def simulate_single_server(n, interarrival, service, seed=None):
    records, free_at, busy, _ = multi_server(n, interarrival, [service], seed)
    total = free_at[0]
    idle = total - busy[0]
    cols = ["Customer", "RD (Arrival)", "Interarrival", "Arrival Time", "RD (Service)", "Service Time",
            "Service Begins", "Waiting Time", "Service Ends", "Time in System", "Server Idle"]
    keys = ["i", "rd_a", "iat", "arrival", "rd_s", "st", "begin", "wait", "end", "system", "idle"]
    rows = [[r[k] for k in keys] for r in records]
    measures = _queue_measures(records, interarrival) + [
        ("Expected service time", service.mean()),
        ("Total server idle time", idle),
        ("Probability server is idle", _ratio(idle, total)),
        ("Server utilization", _ratio(busy[0], total)),
        ("Total simulation time", total),
    ]
    return Result([interarrival, service], cols, rows, measures)


def simulate_multi_server(n, interarrival, services, seed=None):
    if len(services) < 2:
        raise InputError("Multi-server simulation needs at least 2 servers.")
    records, free_at, busy, served = multi_server(n, interarrival, services, seed)
    total = max(free_at)
    cols = ["Customer", "RD (Arrival)", "Interarrival", "Arrival Time", "Server", "RD (Service)",
            "Service Time", "Service Begins", "Waiting Time", "Service Ends", "Time in System"]
    rows = [[r["i"], r["rd_a"], r["iat"], r["arrival"], r["server"] + 1, r["rd_s"], r["st"],
             r["begin"], r["wait"], r["end"], r["system"]] for r in records]
    measures = _queue_measures(records, interarrival) + [("Total simulation time", total)]
    for j, s in enumerate(services):
        p = f"Server {j + 1}: "
        measures += [
            (p + "customers served", served[j]),
            (p + "busy time", busy[j]),
            (p + "utilization", _ratio(busy[j], total)),
            (p + "probability idle", _ratio(total - busy[j], total)),
            (p + "average service time", _ratio(busy[j], served[j])),
            (p + "expected service time", s.mean()),
        ]
    return Result([interarrival, *services], cols, rows, measures)


def simulate_inventory(days, max_level, review_period, begin_inventory, initial_order,
                       initial_arrival, demand, lead_time, holding_cost=0.0,
                       shortage_cost=0.0, order_cost=0.0, seed=None):
    _positive("Number of days", days)
    _positive("Maximum inventory level (M)", max_level, 10**9)
    _positive("Review period (N)", review_period)
    for name, v in [("Beginning inventory", begin_inventory), ("Initial order quantity", initial_order),
                    ("Initial order arrival", initial_arrival), ("Holding cost", holding_cost),
                    ("Shortage cost", shortage_cost), ("Ordering cost", order_cost)]:
        _non_negative(name, v)
    _check_times(demand, "Demand")
    _check_times(lead_time, "Lead time")
    rng = random.Random(seed)
    inventory, backlog = begin_inventory, 0
    pending = []
    if initial_order > 0:
        pending.append((initial_arrival + 1, initial_order))
    rows = []
    sum_end = sum_demand = sum_unmet = shortage_days = backlog_days = 0
    leads, orders = [], []
    for day in range(1, days + 1):
        cycle = (day - 1) // review_period + 1
        day_in = (day - 1) % review_period + 1
        received = sum(q for d, q in pending if d <= day)
        pending = [(d, q) for d, q in pending if d > day]
        filled = min(received, backlog)
        backlog -= filled
        inventory += received - filled
        beginning = inventory
        rd_d, dem = demand.draw(rng)
        sold = min(inventory, dem)
        inventory -= sold
        unmet = dem - sold
        backlog += unmet
        order = rd_l = lead = "-"
        if day_in == review_period:
            on_order = sum(q for _, q in pending)
            qty = max(0, max_level - (inventory - backlog + on_order))
            order = qty
            if qty > 0:
                rd_l, lead = lead_time.draw(rng)
                pending.append((day + lead + 1, qty))
                leads.append(lead)
                orders.append(qty)
        until = min((d for d, _ in pending), default=None)
        until = "-" if until is None else until - day - 1
        rows.append([day, cycle, day_in, received, beginning, rd_d, dem, inventory, unmet,
                     backlog, order, rd_l, lead, until])
        sum_end += inventory
        sum_demand += dem
        sum_unmet += unmet
        shortage_days += unmet > 0
        backlog_days += backlog
    cols = ["Day", "Cycle", "Day in Cycle", "Received", "Beginning Inv.", "RD (Demand)", "Demand",
            "Ending Inv.", "New Shortage", "Total Backorder", "Order Qty", "RD (Lead)",
            "Lead Time", "Days Until Arrival"]
    h, s, o = sum_end * holding_cost, backlog_days * shortage_cost, len(orders) * order_cost
    measures = [
        ("Average ending inventory", sum_end / days),
        ("Number of shortage days", shortage_days),
        ("Probability of a shortage day", shortage_days / days),
        ("Total units short", sum_unmet),
        ("Fill rate (demand met immediately)", 1 - sum_unmet / sum_demand if sum_demand else 1.0),
        ("Average demand per day", sum_demand / days),
        ("Expected demand per day", demand.mean()),
        ("Number of orders placed", len(orders)),
        ("Average order quantity", _ratio(sum(orders), len(orders))),
        ("Average lead time", _ratio(sum(leads), len(leads))),
        ("Expected lead time", lead_time.mean()),
        ("Total holding cost", h),
        ("Total shortage cost", s),
        ("Total ordering cost", o),
        ("Total cost", h + s + o),
        ("Average cost per day", (h + s + o) / days),
    ]
    return Result([demand, lead_time], cols, rows, measures)


def simulate_newspaper(days, quantity, cost, price, scrap, lost_profit, day_types, demands, seed=None):
    _positive("Number of days", days)
    _non_negative("Papers purchased", quantity)
    for name, v in [("Cost", cost), ("Selling price", price), ("Scrap value", scrap),
                    ("Lost profit", lost_profit)]:
        _non_negative(name, v)
    if price < cost:
        raise InputError("Selling price should not be lower than the cost.")
    if scrap > cost:
        raise InputError("Scrap value should not be higher than the cost.")
    for d in demands.values():
        _check_times(d, "Demand")
    rng = random.Random(seed)
    rows = []
    tot = [0.0] * 5
    excess_days = unsold_days = total_demand = 0
    for day in range(1, days + 1):
        rd_t, kind = day_types.draw(rng)
        rd_d, dem = demands[kind].draw(rng)
        sold = min(dem, quantity)
        short = max(dem - quantity, 0)
        left = max(quantity - dem, 0)
        revenue = sold * price
        lost = short * lost_profit
        salvage = left * scrap
        daily_cost = quantity * cost
        profit = revenue - daily_cost - lost + salvage
        money = [round(v, 6) for v in (revenue, lost, salvage, daily_cost, profit)]
        rows.append([day, rd_t, kind, rd_d, dem, *money])
        for i, v in enumerate((revenue, lost, salvage, daily_cost, profit)):
            tot[i] += v
        excess_days += short > 0
        unsold_days += left > 0
        total_demand += dem
    tot = [round(v, 6) for v in tot]
    cols = ["Day", "RD (Type)", "Day Type", "RD (Demand)", "Demand", "Sales Revenue",
            "Lost Profit", "Salvage", "Cost", "Daily Profit"]
    expected = sum(float(p) * demands[t].mean() for t, p in zip(day_types.values, day_types.probs))
    measures = [
        ("Total sales revenue", tot[0]),
        ("Total lost profit", tot[1]),
        ("Total salvage value", tot[2]),
        ("Total cost of newspapers", tot[3]),
        ("Total profit", tot[4]),
        ("Average daily profit", tot[4] / days),
        ("Days with excess demand", excess_days),
        ("Probability of excess demand", excess_days / days),
        ("Days with unsold papers", unsold_days),
        ("Probability of unsold papers", unsold_days / days),
        ("Average daily demand", total_demand / days),
        ("Expected daily demand", expected),
    ]
    return Result([day_types, *demands.values()], cols, rows, measures)


def simulate_event_scheduling(stop_time, interarrival, service, servers=1, seed=None):
    _positive("Stopping time", stop_time, 10000)
    _positive("Number of servers", servers, 10)
    _check_times(interarrival, "Interarrival time")
    _check_times(service, "Service time")
    if any(v <= 0 for v in interarrival.values):
        raise InputError("Interarrival times must be greater than 0 for event scheduling.")
    rng = random.Random(seed)
    DEP, ARR = 0, 1
    fel = [(0, ARR, 1)]
    queue, in_service = [], set()
    arrived_at, waits, system_times = {}, [], []
    clock = 0
    busy_area = queue_area = 0
    max_queue = 0
    rows = []

    def advance(t):
        nonlocal clock, busy_area, queue_area
        busy_area += len(in_service) * (t - clock)
        queue_area += len(queue) * (t - clock)
        clock = t

    def start(c):
        rd, st = service.draw(rng)
        in_service.add(c)
        fel.append((clock + st, DEP, c))
        waits.append(clock - arrived_at[c])
        return f"S{c}: RD {rd} = {st}"

    def snapshot(event, notes):
        text = [f"({'D' if k == DEP else 'A'}, {t}, C{c})" for t, k, c in sorted(fel)]
        text.append(f"(E, {stop_time})")
        rows.append([clock, event, len(queue), len(in_service),
                     " ".join(f"C{c}" for c in queue) or "-", " ".join(text), notes,
                     busy_area, queue_area, max_queue])

    while fel and min(fel)[0] <= stop_time:
        event = min(fel)
        fel.remove(event)
        t, kind, c = event
        advance(t)
        notes = []
        if kind == ARR:
            arrived_at[c] = clock
            rd, iat = interarrival.draw(rng)
            fel.append((clock + iat, ARR, c + 1))
            notes.append(f"A{c + 1}: RD {rd} = {iat}")
            if len(in_service) < servers:
                notes.append(start(c))
            else:
                queue.append(c)
                max_queue = max(max_queue, len(queue))
            label = f"Arrival C{c}"
        else:
            in_service.remove(c)
            system_times.append(clock - arrived_at[c])
            if queue:
                notes.append(start(queue.pop(0)))
            label = f"Departure C{c}"
        snapshot(label, "; ".join(notes))
        if len(rows) > 30000:
            raise InputError("Too many events. Reduce the stopping time.")
    advance(stop_time)
    snapshot("End", "-")
    cols = ["Clock", "Event", "LQ(t)", "LS(t)", "Queue", "Future Event List", "Generated (RD)",
            "B (Busy Time)", "Queue Area", "MQ"]
    measures = [
        ("Total arrivals", len(arrived_at)),
        ("Total departures", len(system_times)),
        ("Total server busy time (B)", busy_area),
        ("Server utilization", busy_area / (servers * stop_time)),
        ("Maximum queue length (MQ)", max_queue),
        ("Time-average queue length", queue_area / stop_time),
        ("Average waiting time (customers who started service)", _ratio(sum(waits), len(waits))),
        ("Average time in system (departed customers)", _ratio(sum(system_times), len(system_times))),
        ("Customers still in system at end", len(queue) + len(in_service)),
    ]
    return Result([interarrival, service], cols, rows, measures)
