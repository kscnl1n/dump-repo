"""
Assignment 6 Starter Code: Discrete-Event Queueing Network & Router Buffer Simulator
Course: Computing Systems Fundamentals (CS 3360)

Instructions for Students:
---------------------------
1. Complete the missing implementation logic marked with 'TODO' comments below.
2. Run the script using Python 3: `python3 assignment6_starter.py`
3. Include your completed code and generated terminal table in your final submission.

Part 1: Single-Server M/M/1/K Router Buffer Simulator (Finite Capacity K = 5)
Part 2: 3-Node Open Jackson Queueing Network Simulator (Web, App, DB Tiers)
"""

import random
import heapq
import math

SEED = 42

# =============================================================================

'''
PART 1: SINGLE-SERVER M/M/1/K ROUTER BUFFER SIMULATOR =============================================================> GRADER: LOOK HERE
i have added flags for your ease of reference to code changes

'''

# =============================================================================

def simulate_mm1k(num_packets=10_000, lam=120.0, mu=160.0, buffer_capacity=5):
    """
    Simulates a single-server packet router with finite buffer capacity K = 5.
    
    Parameters:
      num_packets     : Total number of packets to generate/arrive (e.g., 10,000)
      lam (lambda)    : Expected Poisson arrival rate (packets/second)
      mu              : Expected Exponential service rate (packets/second)
      buffer_capacity : Maximum system capacity K (queue + server)
      
    Returns:
      dict containing simulation metrics (arrived, completed, dropped, drop_rate,
                                           utilization, avg_q, avg_delay_ms)
    """
    random.seed(SEED)
    
    # Event Types: 0 = ARRIVAL, 1 = DEPARTURE
    ARRIVAL, DEPARTURE = 0, 1
    
    # Priority queue for discrete events: tuple of (timestamp, event_type, packet_id)
    event_queue = []
    current_time = 0.0
    
    # Schedule first packet arrival using Inverse Transform Method: -ln(1 - U) / lambda
    inter_arrival = -math.log(1.0 - random.random()) / lam
    heapq.heappush(event_queue, (inter_arrival, ARRIVAL, 1))
    
    # System state variables
    system_occupancy = 0   # Total packets in system (queue + server)
    in_service = False     # Server status: True = BUSY, False = IDLE
    
    # Counter statistics
    total_arrived = 0
    total_completed = 0
    total_dropped = 0
    
    # Packet tracking
    arrival_times = {}     # Maps packet_id -> arrival timestamp
    completed_delays = []  # Stores turnaround delays for completed packets
    # ADDED: PART 1 - finite buffer admission and the queue node data structure ================================================>
    # the router can hold five packets total, but it has only one server. the remaining packets have to wait until that server becomes available.
    # this list is a first-in, first-out (FIFO) ready queue, meaning the packet that has been waiting the longest is served first. unlike the event heap,
    # which orders events by time, this queue orders packets by arrival order. keeping it separate from arrival_times also makes it clear that the
    # dictionary is for measuring delay, not for deciding which packet runs next.

    waiting_queue = []
    
    # Time-weighted statistic accumulation
    last_event_time = 0.0
    area_under_q = 0.0     # Integral of system_occupancy dt
    busy_time = 0.0        # Total time server was busy
    
    next_pid = 2
    
    while event_queue and total_arrived < num_packets:
        event_time, event_type, pid = heapq.heappop(event_queue)
        
        # ---------------------------------------------------------------------
        # TODO 1: Accumulate time-weighted statistics
        #   - Calculate time elapsed since last event: dt = event_time - last_event_time
        #   - Add system_occupancy * dt to area_under_q
        #   - If in_service is True, add dt to busy_time
        #   - Update last_event_time = event_time and current_time = event_time
        # ---------------------------------------------------------------------

        dt = event_time - last_event_time
        area_under_q += system_occupancy * dt
        if in_service:
            busy_time += dt
        last_event_time = event_time
        current_time = event_time
        
        if event_type == ARRIVAL:
            total_arrived += 1
            
            # -----------------------------------------------------------------
            # TODO 2: Handle Packet Arrival Logic
            #   - Check if system_occupancy < buffer_capacity:
            #       - If YES:
            #           1. Increment system_occupancy by 1
            #           2. Record arrival_times[pid] = event_time
            #           3. If server is idle (in_service == False):
            #              - Set in_service = True
            #              - Generate service time: st = -ln(1 - random()) / mu
            #              - Push DEPARTURE event: heapq.heappush(event_queue, (current_time + st, DEPARTURE, pid))
            #       - If NO (Buffer Full):
            #           1. Increment total_dropped by 1
            #   - Schedule next packet arrival if total_arrived < num_packets:
            #       - arr_t = current_time + (-ln(1 - random()) / lam)
            #       - heapq.heappush(event_queue, (arr_t, ARRIVAL, next_pid))
            #       - Increment next_pid
            # -----------------------------------------------------------------

            if system_occupancy < buffer_capacity:
                system_occupancy += 1
                arrival_times[pid] = event_time
                if not in_service:
                    in_service = True
                    service_duration = -math.log(1.0 - random.random()) / mu
                    heapq.heappush(event_queue, (current_time + service_duration, DEPARTURE, pid))
                else:
                    # ADDED: PART 1 - todo 2 (packet arrival and finite buffer admission) ======================================>
                    # if the server is already processing a packet, an admitted packet joins the back of the waiting queue instead 
                    # of starting service. this models a single-server system: only one packet can receive
                    # service at a time, and at most four others can wait when k = 5. the capacity check above prevents the queue 
                    # from growing beyond the hardware buffer. a full system drops the incoming packet.

                    waiting_queue.append(pid)
            else:
                total_dropped += 1
                
            if total_arrived < num_packets:
                next_arr_time = current_time + (-math.log(1.0 - random.random()) / lam)
                heapq.heappush(event_queue, (next_arr_time, ARRIVAL, next_pid))
                next_pid += 1
                
        elif event_type == DEPARTURE:
            # -----------------------------------------------------------------
            # TODO 3: Handle Packet Departure Logic
            #   - Increment total_completed by 1
            #   - Decrement system_occupancy by 1
            #   - Calculate turnaround delay: delay = current_time - arrival_times.pop(pid)
            #   - Append delay to completed_delays list
            #   - If system_occupancy > 0:
            #       - Generate service time for next packet in line
            #       - Push DEPARTURE event for next packet ID
            #   - Else:
            #       - Set in_service = False
            # -----------------------------------------------------------------

            total_completed += 1
            system_occupancy -= 1
            # CHANGED: PART 1 - todo 3 (packet departure and turnaround time) ====================================================>
            # turnaround time is the time from admission to departure, including both time spent waiting in the queue and time 
            # spent receiving service. removing the stored arrival time after service prevents completed
            # packets from accumulating in the tracking dictionary. using pop directly also exposes an invalid packet id 
            # instead of hiding a bug that would make the measured average delay inaccurate

            dep_delay = current_time - arrival_times.pop(pid)
            completed_delays.append(dep_delay)
                
            if system_occupancy > 0:
                next_service = -math.log(1.0 - random.random()) / mu
                # CHANGED: PART 1 - todo 3 (starting service for the next packet) ===================================================>
                # pop(0) removes the oldest waiting packet, which implements FIFOP
                # scheduling. its service duration is sampled from an exponential distribution using inverse transform sampling. 
                # that is the second m in the m/m/1/k model; the first m describes poisson arrivals. scheduling a future departure 
                # on the heap lets the simulation jump to the next event rather than checking every millisecond.

                next_pid_to_serve = waiting_queue.pop(0)
                heapq.heappush(event_queue, (current_time + next_service, DEPARTURE, next_pid_to_serve))
            else:
                in_service = False

    # -------------------------------------------------------------------------
    # TODO 4: Calculate Final Summary Performance Metrics
    #   - drop_rate (%) = (total_dropped / total_arrived) * 100.0
    #   - utilization (%) = (busy_time / current_time) * 100.0
    #   - avg_q = area_under_q / current_time
    #   - avg_delay_ms = mean(completed_delays) * 1000.0
    # -------------------------------------------------------------------------
    drop_rate = (total_dropped / total_arrived * 100.0) if total_arrived > 0 else 0.0
    utilization = (busy_time / current_time * 100.0) if current_time > 0 else 0.0
    avg_q = (area_under_q / current_time) if current_time > 0 else 0.0
    avg_delay_ms = (sum(completed_delays) / len(completed_delays) * 1000.0) if completed_delays else 0.0
    
    # ADDED: PART 1 - todo 4 and table 1 (effective arrival rate) ==================================================================>
    # the offered arrival rate includes every packet that reaches the router, while the effective arrival rate includes only packets 
    # admitted to it. subtracting the dropped packets and dividing by simulated time measures that effective rate in packets per second. 
    # the simulation stops at arrival # 10,000, so an admitted packet may still be waiting or in service. the admission rate is 
    # therefore not exactly the completed-packet throughput for this finite run, although the two approach each other in steady state

    total_admitted = total_arrived - total_dropped
    eff_lambda = total_admitted / current_time if current_time > 0 else 0.0

    # ADDED: PART 1 - finite buffer admission and validation of simulation state ================================================>
    # these assertions check invariants, which are conditions that must remain true if the simulation is behaving correctly. every arriving packet must
    # be completed, dropped, or still in the system. the occupancy must also equal the waiting queue length plus one if the server is busy, and it must
    # stay between zero and the buffer capacity. these checks help detect lost packets, double counting, or a violation of the single-server model.

    assert total_arrived == total_completed + total_dropped + system_occupancy
    assert system_occupancy == len(waiting_queue) + int(in_service)
    assert 0 <= system_occupancy <= buffer_capacity

    return {
        "arrived": total_arrived,
        "completed": total_completed,
        "dropped": total_dropped,
        "drop_rate": drop_rate,
        "utilization": utilization,
        "avg_q": avg_q,
        "avg_delay_ms": avg_delay_ms,
        # ADDED: PART 1 - table 1 and the written report's comparative metrics.
        # returning the effective arrival rate lets the main function compare it
        # with the theoretical rate. returning the pending count also explains why
        # the completed and dropped counts may not add up to 10,000 by themselves
        # for ease of reporting

        "eff_lambda": eff_lambda,
        "pending": system_occupancy,
        "total_time": current_time
    }


# ADDED: PART 1 - step 4 and table 1 (closed-form mathematical verification) =========================================================>
# an m/m/1/k queue has poisson arrivals, exponential service times, one server, and room for at most k packets,
# including the packet currently in service. the offered load rho is lambda / mu, the arrival rate divided by service rate.
# in steady state, the relative probability of occupancy k is proportional to rho raised to the power k.
# dividing each weight by the sum of all the weights makes the probabilities add up to one.
# this is equivalent to the assignment's formula for p0 and also avoids division by zero when the offered load is one.
# because arrivals are poisson, the probability an arrival sees a full buffer equals the steady-state probability
# of the full state (pasta). this is the theoretical packet loss probability. multiplying lambda by one minus
# that probability gives the rate of packets that actually enter the router.
# actual server utilization is the effective arrival rate divided by mu, not the offered load, because dropped packets never receive service
# the average occupancy is the sum of each possible occupancy times its probability. little's law states that
# average occupancy equals effective arrival rate times average turnaround time, so dividing occupancy by the
# effective rate gives the average delay in seconds. multiplying by 1000 converts that delay to milliseconds
# for comparison with the simulation

def theoretical_mm1k(lam=120.0, mu=160.0, buffer_capacity=5):
    rho = lam / mu
    weights = [rho ** k for k in range(buffer_capacity + 1)]
    normalizer = sum(weights)
    probabilities = [weight / normalizer for weight in weights]
    loss = probabilities[buffer_capacity]
    eff_lambda = lam * (1.0 - loss)
    avg_q = sum(k * probability for k, probability in enumerate(probabilities))
    return {
        "drop_rate": loss * 100.0,
        "eff_lambda": eff_lambda,
        "utilization": eff_lambda / mu * 100.0,
        "avg_q": avg_q,
        "avg_delay_ms": avg_q / eff_lambda * 1000.0 if eff_lambda else 0.0,
        "offered_load": rho * 100.0
    }


# =============================================================================
# PART 2: 3-NODE OPEN JACKSON QUEUEING NETWORK SIMULATOR =======================================================================>
# =============================================================================

class QueueNode:
    """Represents a single service facility / node in the Jackson Network."""
    def __init__(self, node_id, mu_rate):
        self.node_id = node_id
        self.mu_rate = mu_rate
        self.queue = []            # Waiting job IDs
        self.in_service = None     # Currently executing job ID
        self.busy_time = 0.0
        self.last_update = 0.0
        self.area_q = 0.0
        self.total_visited = 0


def route_next(node_id):
    """
    Determines next destination node based on transition matrix P:
      Node 1 (Web): 80% -> Node 2 (App), 20% -> Exit (0)
      Node 2 (App): 25% -> Node 1 (Web), 50% -> Node 3 (DB), 25% -> Exit (0)
      Node 3 (DB) : 50% -> Node 2 (App), 50% -> Exit (0)
    """
    r = random.random()
    if node_id == 1:
        return 2 if r < 0.80 else 0
    elif node_id == 2:
        if r < 0.25:
            return 1
        elif r < 0.75:
            return 3
        else:
            return 0
    elif node_id == 3:
        return 2 if r < 0.50 else 0
    return 0


def simulate_jackson_network(num_external_jobs=10_000):
    """
    Simulates an Open Jackson Network with 3 server nodes and feedback loops.
    """
    random.seed(SEED)
    
    gamma = [30.0, 20.0, 0.0]  # External arrival rates (jobs/sec)
    mu = [100.0, 100.0, 50.0]  # Service rates (jobs/sec)
    
    nodes = {i: QueueNode(i, mu[i - 1]) for i in (1, 2, 3)}
    
    # Event Types: 0 = EXTERNAL_ARR, 1 = SERVICE_DEP
    EXT_ARR, DEP = 0, 1

    # ADDED: PART 2 - step 2 (probabilistic routing and internal arrivals) =======================================================>
    # an open jackson network accepts new requests from outside and can route existing requests between servers before they exit.
    # an internal arrival is a new visit to a node, not a new external request. separating these event types keeps feedback traffic
    # from counting toward the 10,000-job limit and preserves each job's original entry time for response time

    INT_ARR = 2
    eq = []
    
    # Schedule initial external arrivals for nodes with gamma > 0
    # CHANGED: PART 2 - step 1 and the event priority queue's unique job id requirement =========================================>
    # nodes 1 and 2 have separate poisson arrival streams, each with its own arrival rate. inverse transform
    # sampling generates an exponentially distributed interval before the next request in each stream.
    # the starter assigned the same id to both initial requests. if two active jobs share an id, one can overwrite
    # the other's timestamp in the dictionary, which corrupts response time measurements. incrementing the id whenever
    # an external arrival is scheduled gives each request its own identity, even when requests enter the network through different servers

    next_job_id = 1
    for node_id in (1, 2):
        arr_time = -math.log(1.0 - random.random()) / gamma[node_id - 1]
        heapq.heappush(eq, (arr_time, EXT_ARR, node_id, next_job_id))
        next_job_id += 1

    total_ext_arrivals = 0
    job_arrival_times = {}
    completed_job_delays = []
    sim_time = 0.0
    
    while eq and total_ext_arrivals < num_external_jobs:
        t, ev_type, nid, jid = heapq.heappop(eq)
        
        # Update node queue areas
        for node in nodes.values():
            dt = t - node.last_update
            occupancy = len(node.queue) + (1 if node.in_service is not None else 0)
            node.area_q += occupancy * dt
            if node.in_service is not None:
                node.busy_time += dt
            node.last_update = t
            
        sim_time = t
        
        if ev_type == EXT_ARR:
            total_ext_arrivals += 1
            job_arrival_times[jid] = t
            
            # Route external arrival to node nid
            target = nodes[nid]
            target.total_visited += 1
            if target.in_service is None:
                target.in_service = jid
                st = -math.log(1.0 - random.random()) / target.mu_rate
                heapq.heappush(eq, (t + st, DEP, nid, jid))
            else:
                target.queue.append(jid)
                
            if total_ext_arrivals < num_external_jobs and gamma[nid - 1] > 0:
                nxt_t = t + (-math.log(1.0 - random.random()) / gamma[nid - 1])
                heapq.heappush(eq, (nxt_t, EXT_ARR, nid, next_job_id))
                next_job_id += 1
                
        elif ev_type == INT_ARR:

            # ADDED: PART 2 - steps 2 and 3 (internal routing and per-node metrics) ==================================================>
            # this handles a job arriving from another server, including one that is returning to a server it has
            # already visited. the receiving node counts each visit when estimating its effective arrival rate.
            # if the node is idle, the job begins an exponentially distributed service period and a departure is
            # scheduled in the event heap otherwise, it waits at the back of the node's fifo queue. each node has
            # its own single server, so different nodes can be busy over overlapping simulated time intervals even
            # though events are handled one at a time. the original job id and entry time stay unchanged

            target = nodes[nid]
            target.total_visited += 1
            if target.in_service is None:
                target.in_service = jid
                st = -math.log(1.0 - random.random()) / target.mu_rate
                heapq.heappush(eq, (t + st, DEP, nid, jid))
            else:
                target.queue.append(jid)

        elif ev_type == DEP:
            target = nodes[nid]

            # ADDED: PART 2 - step 2 (service departure and node state validation) =================================================>
            # a single-server queue can only complete the job that currently occupies its server. this assertion catches a stale or
            # duplicate departure event before the wrong job can be routed or counted.

            assert target.in_service == jid
            next_dest = route_next(nid)
            
            if target.queue:
                next_jid = target.queue.pop(0)
                target.in_service = next_jid
                st = -math.log(1.0 - random.random()) / target.mu_rate
                heapq.heappush(eq, (t + st, DEP, nid, next_jid))
            else:
                target.in_service = None
                
            if next_dest != 0:

                # CHANGED: PART 2 - step 2 and the feedback loop reflection question =================================================>
                #uses transition probabilities to select the next server or exit
                # internal arrivals are scheduled at time t because transmission delay is ignored.
                # each visit to a server generates a new random service duration.
                # the event heap handles cyclic routes without recursion or call stack growth.
                # requests can revisit servers, following the same probabilities each time.

                heapq.heappush(eq, (t, INT_ARR, next_dest, jid))
            else:

                # CHANGED: PART 2 - step 3 (overall response time and completed jobs) ==============================================>
                # only network exits count as completed requests; subtracting the entry time from the exit time includes all queueing, service, and feedback loop delays.
                # popping the original timestamp removes the tracking entry and raises an error if the job id is missing.

                completed_job_delays.append(t - job_arrival_times.pop(jid))

    results = {}
    for nid, node in nodes.items():
        results[nid] = {
            "eff_lambda": node.total_visited / sim_time if sim_time > 0 else 0.0,
            "utilization": (node.busy_time / sim_time * 100.0) if sim_time > 0 else 0.0,
            "avg_q": (node.area_q / sim_time) if sim_time > 0 else 0.0
        }
    results["w_total"] = (sum(completed_job_delays) / len(completed_job_delays) * 1000.0) if completed_job_delays else 0.0
    results["sim_time"] = sim_time

    # ADDED: PART 2 - step 3 and table 2 (overall network performance) ==============================================================>
    # per-node arrival rates include internal visits, while external arrivals count each new request once.
    # summing the time-weighted node occupancies gives the average number of requests in the system.
    # the simulation stops at the final external arrival, so some requests may still be pending.
    # response time only includes completed requests, so results may differ from steady-state values.

    results["arrived"] = total_ext_arrivals
    results["completed"] = len(completed_job_delays)
    results["pending"] = len(job_arrival_times)
    results["avg_q_total"] = sum(results[nid]["avg_q"] for nid in nodes)
    results["external_rate"] = total_ext_arrivals / sim_time if sim_time > 0 else 0.0

    # ADDED: PART 2 - job tracking and the feedback loop reflection question =========================================================>
    # requests that have not exited must be queued, receiving service, or awaiting
    # an internal arrival event. future external arrivals are excluded because
    # they have not entered the network. comparing active ids with the timestamp
    # dictionary ensures no requests were duplicated, lost, or incorrectly tracked.
    # the final assertion verifies that all arrived requests are completed or pending.

    active_ids = [jid for node in nodes.values() for jid in node.queue]
    active_ids.extend(node.in_service for node in nodes.values() if node.in_service is not None)
    active_ids.extend(jid for _, event_type, _, jid in eq if event_type == INT_ARR)
    assert len(active_ids) == len(set(active_ids)) == results["pending"]
    assert set(active_ids) == set(job_arrival_times)
    assert results["arrived"] == results["completed"] + results["pending"]

    return results


# ADDED: PART 2 - theoretical validation and table 2 (jackson traffic equations) ====================================================>
# each node receives external traffic plus a fraction of the departures from
# other nodes. the effective arrival rates must account for traffic splitting,
# merging, and feedback, because the same job can visit a server several times.
# the assignment's routing probabilities give these three flow balance equations:

# lambda1 = 30 + 0.25*lambda2
# lambda2 = 20 + 0.80*lambda1 + 0.50*lambda3
# lambda3 = 0.50*lambda2
# substituting lambda1 and lambda3 into lambda2 gives
# lambda2*(1 - 0.80*0.25 - 0.50*0.50) = 20 + 0.80*30

# solving for lambda2 first gives the effective rates of all three servers. the result is 50, 80, and 40 requests per second, respectively. each node
# behaves as an m/m/1 queue in the steady-state open jackson network model utilization is lambda_i / mu_i. each utilization must be below one for a
# stable infinite-capacity queue, meaning service can keep up with arrivals on average. the mean number of requests at a node is rho / (1 - rho), which
# grows rapidly as utilization approaches one. little's law applied to the entire network uses the total occupancy and the external arrival rate of
# 50 requests per second, not the sum of all node visit rates. this avoids counting feedback visits as if they were independent external requests

def theoretical_jackson():
    gamma = [30.0, 20.0, 0.0]
    mu = [100.0, 100.0, 50.0]
    lam2 = (gamma[1] + 0.80 * gamma[0]) / (1.0 - 0.80 * 0.25 - 0.50 * 0.50)
    rates = [gamma[0] + 0.25 * lam2, lam2, 0.50 * lam2]
    results = {}
    for nid in (1, 2, 3):
        rho = rates[nid - 1] / mu[nid - 1]
        results[nid] = {
            "eff_lambda": rates[nid - 1],
            "service_rate": mu[nid - 1],
            "utilization": rho * 100.0,
            "avg_q": rho / (1.0 - rho)
        }
    results["external_rate"] = sum(gamma)
    results["avg_q_total"] = sum(results[nid]["avg_q"] for nid in (1, 2, 3))
    results["w_total"] = results["avg_q_total"] / results["external_rate"] * 1000.0
    return results


# =============================================================================
# MAIN RUNNER & RESULTS SUMMARY
# =============================================================================

def main():
    print("=" * 75)
    print("CS 3360 Assignment 6: Queueing Network & Router Buffer Simulator")
    print("=" * 75)
    
    print("\n[PART 1] Single-Server M/M/1/K Router Buffer Simulation (K = 5)")
    print("-" * 75)
    p1 = simulate_mm1k()
    # CHANGED: PART 1 - required comparative output table (table 1) =============================================================>
    # empirical values are measurements from the stochastic simulation, while theoretical values describe the long-run mathematical model. placing them
    # side by side helps ensure the program behaves as expected without forcing the simulated results to match the theory exactly. 
    # the formula column shows how each analytical quantity is obtained. the theoretical completed count is an approximation based 
    # on admissions, since the actual run may end with packets still waiting or in service.
    th1 = theoretical_mm1k()
    n = p1["arrived"]
    expected_drops = n * th1["drop_rate"] / 100.0
    print(f"{'Metric':<29} | {'Empirical':>14} | {'Theoretical':>14} | Formula")
    print("-" * 100)
    rows = [
        ("Total packets arrived", f"{n:,}", f"{n:,}", "Input"),
        ("Packets completed", f"{p1['completed']:,}", f"~{n - expected_drops:,.0f}", "N * (1 - P_K), approx."),
        ("Packets dropped", f"{p1['dropped']:,}", f"~{expected_drops:,.0f}", "N * P_K"),
        ("Packets still in system", f"{p1['pending']:,}", "--", "Arrived - dropped - completed"),
        ("Drop rate (%)", f"{p1['drop_rate']:.2f}", f"{th1['drop_rate']:.2f}", "P_K * 100"),
        ("Effective rate (packets/s)", f"{p1['eff_lambda']:.2f}", f"{th1['eff_lambda']:.2f}", "lambda * (1 - P_K)"),
        ("Server utilization (%)", f"{p1['utilization']:.2f}", f"{th1['utilization']:.2f}", "lambda_eff / mu * 100"),
        ("Avg occupancy (packets)", f"{p1['avg_q']:.3f}", f"{th1['avg_q']:.3f}", "sum(k * P_k)"),
        ("Avg turnaround delay (ms)", f"{p1['avg_delay_ms']:.2f}", f"{th1['avg_delay_ms']:.2f}", "q / lambda_eff * 1000"),
        ("Simulated time (s)", f"{p1['total_time']:.3f}", "--", "Last arrival timestamp")
    ]
    for metric, empirical, theoretical, formula in rows:
        print(f"{metric:<29} | {empirical:>14} | {theoretical:>14} | {formula}")
    print(f"Offered load (lambda / mu): {th1['offered_load']:.2f}%")
    print("Theoretical completed count approximates admitted packets; unfinished packets may remain.")

    print("\n[PART 2] 3-Node Open Jackson Queueing Network Simulation")
    print("-" * 75)
    p2 = simulate_jackson_network()

    # CHANGED: PART 2 - required comparative output table (table 2) =================================================================>
    # the table compares effective arrival rates, utilization, and average occupancy at each server
    # against the jackson network predictions. a bottleneck is the most heavily utilized resource
    # relative to its service capacity, not necessarily the server receiving the most requests. the app
    # and database servers both have theoretical utilization of 80 percent, so both are marked as
    # bottlenecks. the database serves fewer requests per second but has half the app server's service rate.

    th2 = theoretical_jackson()
    max_util = max(th2[nid]["utilization"] for nid in (1, 2, 3))
    print(f"{'Node':<12} | {'Rate sim':>9} | {'Rate th':>9} | {'Mu':>6} | {'Util sim %':>10} | {'Util th %':>10} | {'q sim':>7} | {'q th':>7} | Bottleneck (th)")
    print("-" * 110)
    names = {1: "1 (Web)", 2: "2 (App)", 3: "3 (DB)"}
    for nid in (1, 2, 3):
        r = p2[nid]
        th = th2[nid]
        bottleneck = "Yes (Tie)" if math.isclose(th["utilization"], max_util) else "No"
        print(f"{names[nid]:<12} | {r['eff_lambda']:9.2f} | {th['eff_lambda']:9.2f} | {th['service_rate']:6.1f} | {r['utilization']:10.2f} | {th['utilization']:10.2f} | {r['avg_q']:7.3f} | {th['avg_q']:7.3f} | {bottleneck}")
    print("-" * 110)

    # ADDED: PART 2 - table 2 system totals and observed bottleneck identification =================================================>
    # the network summary includes completed requests, remaining requests, mean total occupancy,
    # and end-to-end response time. the theoretical bottlenecks are based on the traffic equations,
    # while the observed bottleneck is based on measured busy time divided by simulated time. random
    # arrival, service, and routing samples can cause small differences between servers that have the
    # same theoretical utilization. showing both results distinguishes a finite simulation observation from a steady-state prediction

    observed_max = max(p2[nid]["utilization"] for nid in (1, 2, 3))
    observed = ", ".join(names[nid] for nid in (1, 2, 3) if math.isclose(p2[nid]["utilization"], observed_max))
    print(f"{'System metric':<32} | {'Empirical':>14} | {'Theoretical':>14}")
    print("-" * 67)
    print(f"{'External requests arrived':<32} | {p2['arrived']:>14,} | {p2['arrived']:>14,}")
    print(f"{'Completed requests':<32} | {p2['completed']:>14,} | {'--':>14}")
    print(f"{'Requests still in network':<32} | {p2['pending']:>14,} | {'--':>14}")
    print(f"{'External arrival rate (req/s)':<32} | {p2['external_rate']:14.2f} | {th2['external_rate']:14.2f}")
    print(f"{'Total occupancy (requests)':<32} | {p2['avg_q_total']:14.3f} | {th2['avg_q_total']:14.3f}")
    print(f"{'Total response time (ms)':<32} | {p2['w_total']:14.2f} | {th2['w_total']:14.2f}")
    print(f"{'Simulated time (s)':<32} | {p2['sim_time']:14.3f} | {'--':>14}")
    print(f"Observed highest utilization: Node {observed}")
    print("Rates are in requests/second; occupancy includes jobs in service.")
    print("Both simulations stop at the last external arrival; delays use completed jobs only.")
    print("=" * 75)


if __name__ == "__main__":
    main()
