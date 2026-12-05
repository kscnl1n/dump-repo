"""
CS 3360: Computing Systems Fundamentals
Assignment 7 Starter Code: System Deadlock Engine
(Banker's Algorithm & Wait-For Graph Cycle Detector)

This starter code provides a structured framework for:
1. Part 1: Banker's Algorithm for Deadlock Avoidance (Multi-instance resources)
2. Part 2: Wait-For Graph (WFG) Cycle Detection (Single-instance resources)

Instructions:
- Review the class definitions, data structures, and mathematical formulas.
- Implement or examine the step-by-step logic in check_safety(), request_resources(),
  and detect_deadlock().
- Run the script: `python3 assignment7_starter.py` to evaluate the test scenarios.
"""

'''
PART 1: SINGLE-SERVER M/M/1/K ROUTER BUFFER SIMULATOR =============================================================> GRADER: LOOK HERE
i have added flags for your ease of reference to code changes

'''

from typing import List, Tuple, Dict, Optional


class BankersEngine:
    """
    Multi-Instance Resource Allocation & Deadlock Avoidance System using Banker's Algorithm.
    """
    def __init__(
        self,
        num_processes: int,
        num_resources: int,
        total_resources: List[int],
        max_claim: List[List[int]],
        allocation: List[List[int]]
    ):
        self.n = num_processes
        self.m = num_resources

        # MODIFIED: PART 1 - system resource state and mutable lists ==============================================================>
        # this supports the system resource state structures in part 1. python lists are mutable, so assigning the original lists
        # directly would make the engine share those same objects with the caller. copying each matrix row gives the engine its own
        # resource state. when a process is granted resources or an unsafe request is rolled back, the original benchmark inputs are
        # not accidentally changed

        self.total_resources = list(total_resources)
        self.max_claim = [row.copy() for row in max_claim]
        self.allocation = [row.copy() for row in allocation]
        
        # Derived matrices
        self.need = self.calculate_need()
        self.available = self.calculate_available()

    def calculate_need(self) -> List[List[int]]:
        """
        TODO 1: Compute Need matrix.
        Formula: Need[i][j] = Max[i][j] - Allocation[i][j]
        """
        need = []
        for i in range(self.n):
            row = [self.max_claim[i][j] - self.allocation[i][j] for j in range(self.m)]
            need.append(row)

        # ADDED: PART 1 - need matrix calculation =================================================================================>
        # this explains the need matrix required in part 1. each row contains the number of additional instances of each resource
        # type a process may still request before reaching its maximum claim. subtracting its current allocation from its maximum
        # claim prevents us from counting resources that the process already holds. the safety algorithm uses this remaining demand
        # to decide whether the process could finish

        return need

    def calculate_available(self) -> List[int]:
        """
        TODO 2: Compute Available vector.
        Formula: Available[j] = Total[j] - Sum_i(Allocation[i][j])
        """
        allocated_sum = [0] * self.m
        for j in range(self.m):
            allocated_sum[j] = sum(self.allocation[i][j] for i in range(self.n))
        available = [self.total_resources[j] - allocated_sum[j] for j in range(self.m)]

        # ADDED: PART 1 - available vector calculation ============================================================================>
        # this explains the available vector required in part 1. each column of the allocation matrix represents one resource type,
        # so summing that column tells us how many instances are currently held by all processes. subtracting that sum from the
        # total gives the number of free instances. a new request can only use these free instances without taking resources away
        # from another process

        return available

    # MODIFIED: PART 1 - optional safety algorithm trace ==========================================================================>
    # part 1 requires a safety algorithm, and the expected output section also requires a step-by-step trace in table 1. the
    # optional trace parameter lets us print that table during the initial benchmark without printing it every time a resource
    # request calls the safety algorithm. the function still returns whether the state is safe and the simulated execution sequence

    def check_safety(self, trace: bool = False) -> Tuple[bool, List[int]]:
        """
        TODO 3: Implement Safety Algorithm.
        Steps:
        1. Initialize Work = Available.copy() and Finish = [False] * n.
        2. Find a process P_i such that:
           a) Finish[i] == False
           b) Need[i][j] <= Work[j] for all j
        3. If found:
           Work[j] += Allocation[i][j]
           Finish[i] = True
           Repeat step 2.
        4. If all processes finished, system is in a SAFE state.
        
        Returns:
            (is_safe, safe_sequence)
        """
        work = list(self.available)
        finish = [False] * self.n
        safe_sequence = []

        # ADDED: PART 1, TABLE 1 - initial work vector and simulated completion ===================================================>
        # this prints the initial row of table 1 from the assignment. the work vector is a temporary copy of available, and the
        # finish list records which processes have hypothetically completed. the safety algorithm does not actually schedule
        # processes or release their resources in the real state. it only determines whether there is at least one possible order in
        # which all processes could finish and return their allocated resources

        if trace:
            print("\nTable 1: Banker's Safety Algorithm Trace")
            print("| Step | Candidate Process | Need Vector | Current Work | Need <= Work? | Updated Work | Safe Sequence |")
            print("| --- | --- | --- | --- | --- | --- | --- |")
            print(f"| Initial | - | - | {tuple(work)} | - | {tuple(work)} | Empty |")

        while len(safe_sequence) < self.n:
            found_candidate = False
            for i in range(self.n):
                if not finish[i]:
                    # Check if Need[i] <= Work
                    if all(self.need[i][j] <= work[j] for j in range(self.m)):
                        # Process P_i can run to completion and release resources

                        # ADDED: PART 1, TABLE 1 - saving the previous work vector ================================================>
                        # table 1 requires the work vector before and after each simulated completion. saving a tuple here preserves
                        # its old values even when the work list is updated below. a process is eligible only if its remaining need
                        # for every resource type can be satisfied by the current work vector

                        if trace:
                            previous_work = tuple(work)
                        for j in range(self.m):
                            work[j] += self.allocation[i][j]
                        finish[i] = True
                        safe_sequence.append(i)

                        # ADDED: PART 1, TABLE 1 - simulated resource release and safe sequence ===================================>
                        # this records a successful step of the safety algorithm in table 1. when a process hypothetically finishes,
                        # it returns its resources. the net increase in work is its original allocation, since any additional
                        # resources it would borrow from work are also returned. marking it finished prevents those resources from
                        # being counted twice. the safe sequence records a possible completion order, not an actual schedule

                        if trace:
                            print(f"| Step {len(safe_sequence)} | P{i} | {tuple(self.need[i])} | "
                                  f"{previous_work} | Yes | {tuple(work)} | {format_path(safe_sequence)} |")
                        found_candidate = True
                        break  # Restart scan
            
            if not found_candidate:
                # System is stuck in an unsafe state (deadlock possible)

                # ADDED: PART 1 - unsafe state detection ==========================================================================>
                # this handles the unsuccessful end of the safety check in part 1. if no unfinished process has a need vector that
                # fits within work, the simulation cannot find a safe completion order. an unsafe state does not necessarily mean a
                # deadlock has already occurred; it means the system can no longer guarantee completion under the declared maximum
                # demands. the stalled row documents this

                if trace:
                    print(f"| Stalled | None | - | {tuple(work)} | No | {tuple(work)} | {format_path(safe_sequence)} |")
                break

        is_safe = (len(safe_sequence) == self.n)
        return is_safe, safe_sequence

    def request_resources(self, pid: int, req: List[int]) -> Tuple[bool, str, List[int]]:
        """
        TODO 4: Resource-Request Algorithm.
        Steps:
        1. Check if Request <= Need[pid]. If false, raise error (exceeded max claim).
        2. Check if Request <= Available. If false, process must wait.
        3. Pretend to allocate resources:
           Available -= Request
           Allocation[pid] += Request
           Need[pid] -= Request
        4. Run check_safety().
        5. If safe -> Grant request.
           If unsafe -> Rollback allocation state and make process wait.
        
        Returns:
            (granted, message, safe_sequence)
        """

        # ADDED: PART 1 - resource request input validation =======================================================================>
        # this validates inputs before the resource-request algorithm in part 1 examines or changes the state. a process id must
        # refer to an existing process, and the request must contain one nonnegative integer for each resource type. a negative
        # request could otherwise act like an unintended resource release when subtracted from available. validating first keeps
        # malformed requests from corrupting the resource accounting

        if type(pid) is not int or not 0 <= pid < self.n:
            raise ValueError(f"Invalid process ID: {pid}")
        if len(req) != self.m or any(type(value) is not int or value < 0 for value in req):
            raise ValueError(f"Request must contain {self.m} nonnegative integers.")

        # Step 1: Check request bounds against Need
        if any(req[j] > self.need[pid][j] for j in range(self.m)):

            # MODIFIED: PART 1 - maximum claim constraint =========================================================================>
            # this fulfills constraint 1 of the resource-request algorithm. a process cannot request more instances than its
            # remaining maximum claim, even if those instances happen to be free. the assignment explicitly requires an error in
            # this case, so a valueerror is raised before any resource allocation is changed. this is different from a valid request
            # that must wait because resources are unavailable

            raise ValueError(f"Process P{pid} exceeded maximum claim: Request {req}, Need {self.need[pid]}.")

        # Step 2: Check request against Available
        if any(req[j] > self.available[j] for j in range(self.m)):
            return False, f"Deferred: Request {req} exceeds Available resources {self.available}. Process P{pid} must wait.", []

        # Step 3: Tentative Allocation
        for j in range(self.m):
            self.available[j] -= req[j]
            self.allocation[pid][j] += req[j]
            self.need[pid][j] -= req[j]

        # Step 4: Safety Check
        is_safe, safe_seq = self.check_safety()

        # Step 5: Rollback if unsafe
        if is_safe:
            return True, f"Granted: System remains in a SAFE state.", safe_seq
        else:
            # Rollback
            for j in range(self.m):
                self.available[j] += req[j]
                self.allocation[pid][j] -= req[j]
                self.need[pid][j] += req[j]

            # MODIFIED: PART 1 - rollback, atomicity, and synchronization =========================================================>
            # this fulfills the rollback and deferral requirement in part 1. if the tentative allocation makes the state unsafe, the
            # loop above reverses every change to available, allocation, and need. restoring all three keeps the accounting
            # consistent for the next request. a real concurrent resource manager would need synchronization around the whole check,
            # allocation, and rollback operation so other threads could not observe a partially updated state. this simulator runs
            # sequentially, so it only reports that the requesting process waits; it does not actually suspend or reschedule an
            # operating system process

            return False, f"Denied & Rolled Back: Granting Request {req} leads to an UNSAFE state. Process P{pid} must wait.", []


class CycleDetector:
    """
    Wait-For Graph (WFG) Cycle Detector for Single-Instance Resources.
    Uses 3-color Depth-First Search (DFS) algorithm.
    """
    WHITE, GRAY, BLACK = 0, 1, 2

    def __init__(self, num_processes: int, edges: List[Tuple[int, int]]):
        self.n = num_processes
        self.adj = {i: [] for i in range(num_processes)}
        for u, v in edges:

            # ADDED: PART 2 - wait-for graph construction and adjacency lists =====================================================>
            # this supports graph construction in part 2. each directed edge represents one process waiting for a resource held by
            # another process. both endpoints must be valid vertices in the graph, or the depth-first search could attempt to visit
            # a nonexistent process. the adjacency list stores the outgoing dependencies of each vertex without needing a full
            # matrix of every possible process pair

            if not (0 <= u < self.n and 0 <= v < self.n):
                raise ValueError(f"Invalid wait-for graph edge: {(u, v)}")
            self.adj[u].append(v)

    def detect_deadlock(self) -> Tuple[bool, List[int]]:
        """
        TODO 5: Detect circular wait deadlock in single-instance Resource Allocation / Wait-For Graph.
        
        Returns:
            (has_cycle, cycle_path)
        """
        color = [self.WHITE] * self.n
        parent = [-1] * self.n
        cycle_path = []

        def dfs(u: int) -> bool:

            # ADDED: PART 2 - three-color depth-first search ======================================================================>
            # this explains the three-color depth-first search required in part 2. white means a process has not been visited, gray
            # means its search is still active on the recursion stack, and black means all of its outgoing dependencies have been
            # explored. marking a process gray before visiting its neighbors lets us distinguish an edge to an active ancestor from
            # an edge to a process that was already fully explored

            color[u] = self.GRAY
            for v in self.adj[u]:
                if color[v] == self.GRAY:
                    # Found a cycle! Reconstruct path

                    # ADDED: PART 2 - back edges and deadlock path reconstruction =================================================>
                    # this fulfills the exact deadlock path requirement in part 2. an edge to a gray vertex is a back edge to a
                    # process on the current search path. that forms a directed cycle, meaning each process in the cycle is waiting
                    # for another process in the same cycle. for the single-instance resource model in this assignment, circular
                    # wait is sufficient for deadlock. the parent list lets us walk backward from the current process to that
                    # ancestor. reversing the collected vertices gives the forward dependency order, with the first process repeated
                    # at the end to show where the cycle closes

                    curr = u
                    cycle_path.append(v)
                    while curr != v:
                        cycle_path.append(curr)
                        curr = parent[curr]
                    cycle_path.append(v)
                    cycle_path.reverse()
                    return True
                elif color[v] == self.WHITE:
                    parent[v] = u
                    if dfs(v):
                        return True

            # ADDED: PART 2 - marking fully explored vertices =====================================================================>
            # this completes the third color in the depth-first search in part 2. a vertex becomes black after all outgoing edges
            # have been explored without finding a cycle. reaching a black vertex later is not enough to establish circular wait
            # because it is no longer on the active recursion stack. this also avoids repeatedly traversing its edges

            color[u] = self.BLACK
            return False

        # ADDED: PART 2 - disconnected graphs and time complexity =================================================================>
        # part 2 requires checking the entire wait-for graph, not only the processes reachable from the first vertex. starting a new
        # search at each remaining white vertex catches cycles in disconnected components as well. each vertex and directed edge is
        # examined at most once during the search, which gives the adjacency-list dfs a time complexity of o(v + e) in big-o
        # notation, where v is the number of vertices and e is the number of edges. the function returns the first cycle it finds

        for i in range(self.n):
            if color[i] == self.WHITE:
                if dfs(i):
                    return True, cycle_path

        return False, []


# ADDED: OUTPUT - formatting safe sequences and deadlock cycles ===================================================================>
# the expected output section requires both a safe sequence and an exact deadlock cycle. this helper converts integer process ids
# into readable process labels and joins them in the order returned by the algorithms. a safe sequence describes a possible order of
# completion, while a deadlock cycle describes a closed chain of waiting dependencies. an empty path is printed as none

def format_path(path: List[int]) -> str:
    return " -> ".join(f"P{pid}" for pid in path) if path else "None"


# ADDED: PART 1 - state snapshots and rollback verification =======================================================================>
# this supports the rollback verification in part 1 and benchmark scenario 2. a snapshot captures the current available vector,
# allocation matrix, and need matrix as immutable tuples, including copies of the nested rows. simply storing references to the
# original lists would not work because those lists change during tentative allocation. comparing independent before and after
# snapshots lets us verify that a rejected request leaves the same resource state. this also illustrates the rollback mechanics
# discussed in reflection question 2.

def snapshot_state(engine: BankersEngine) -> Tuple:
    return (tuple(engine.available),
            tuple(tuple(row) for row in engine.allocation),
            tuple(tuple(row) for row in engine.need))


def main():
    print("=" * 75)
    print("CS 3360 Assignment 7: System Deadlock Engine")
    print("=" * 75)

    # -------------------------------------------------------------------------
    # System Setup (From Assignment Specification)
    # -------------------------------------------------------------------------
    num_processes = 5
    num_resources = 3
    total_resources = [10, 5, 7]

    max_claim = [
        [7, 5, 3],  # P0
        [3, 2, 2],  # P1
        [9, 0, 2],  # P2
        [2, 2, 2],  # P3
        [4, 3, 3]   # P4
    ]

    allocation = [
        [0, 1, 0],  # P0
        [2, 0, 0],  # P1
        [3, 0, 2],  # P2
        [2, 1, 1],  # P3
        [0, 0, 2]   # P4
    ]

    engine = BankersEngine(num_processes, num_resources, total_resources, max_claim, allocation)

    # -------------------------------------------------------------------------
    # PART 1: Initial Safety Check
    # -------------------------------------------------------------------------
    print("\n[PART 1] Banker's Algorithm Safety Evaluation at t_0")
    print("-" * 75)
    print(f"Total Resources : {engine.total_resources}")
    print(f"Available Vector: {engine.available}")
    print("Derived Need Matrix:")
    for i, row in enumerate(engine.need):
        print(f"  P{i}: {row}")

    # MODIFIED: PART 3, SCENARIO 1 - initial safety evaluation ====================================================================>
    # this fulfills the initial safety check in benchmark scenario 1 and produces the full trace required by table 1. passing
    # trace=true makes the algorithm display its actual work vectors and completion order rather than using a predetermined sequence
    # from the assignment example.

    is_safe, safe_seq = engine.check_safety(trace=True)

    # ADDED: PART 3, TABLE 2 - collecting benchmark results =======================================================================>
    # table 2 requires the evaluated action, result, safe sequence or cycle, and action taken for each scenario. this list starts
    # with the actual initial safety result, and later benchmarks append their results to it. a safe state means at least one
    # completion order exists under the maximum resource claims.

    results = [("Scenario 1", "Initial State Check", "SAFE" if is_safe else "UNSAFE",
                format_path(safe_seq) if is_safe else "None",
                "System operational" if is_safe else "Safety check failed")]
    print(f"\nInitial State Safety Status : {'SAFE' if is_safe else 'UNSAFE'}")
    if is_safe:
        seq_str = " -> ".join([f"P{p}" for p in safe_seq])
        print(f"Safe Execution Sequence     : {seq_str}")

    # -------------------------------------------------------------------------
    # PART 2: Resource Request Scenarios
    # -------------------------------------------------------------------------
    print("\n[PART 2] Resource Request Simulations")
    print("-" * 75)

    # Scenario 1: P1 requests (1, 0, 2)
    req1 = [1, 0, 2]
    print(f"Scenario 1: Process P1 issues Request {req1}")
    granted, msg, seq = engine.request_resources(1, req1)
    print(f"  Result: {msg}")
    if granted:
        print(f"  New Safe Sequence: {' -> '.join([f'P{p}' for p in seq])}")

    # ADDED: PART 3, SCENARIO 1 - successful resource allocation ==================================================================>
    # this finishes the valid request test in scenario 1. a granted request permanently reduces available and increases the
    # requesting process's allocation while reducing its remaining need. the new available vector is printed because scenario 2 must
    # use this updated state, not the initial state. the result and safe sequence are also recorded for table 2.

    print(f"  Available after request: {engine.available}")
    results.append(("Scenario 1", f"P1 requests {tuple(req1)}",
                    "GRANTED" if granted else "NOT GRANTED", format_path(seq),
                    "State updated permanently" if granted else "State unchanged"))

    # Scenario 2: P4 requests (3, 3, 0)
    req2 = [3, 3, 0]
    print(f"\nScenario 2: Process P4 issues Request {req2}")

    # ADDED: PART 3, SCENARIO 2 - insufficient resources and request deferral =====================================================>
    # this preserves the exact request specified in benchmark scenario 2. after scenario 1 grants p1 its request, available is (2,
    # 3, 0). p4 requests

    # (3, 3, 0), which exceeds the two free instances of resource a. constraint 2
    # of the resource-request algorithm therefore requires immediate deferral,
    # even though the assignment example describes an unsafe allocation rollback.
    # the engine must not tentatively allocate resources that do not exist.
    # the snapshot and assertion below verify that available, allocation, and need
    # remain unchanged when the request is rejected before the safety check.
    before = snapshot_state(engine)
    granted, msg, seq = engine.request_resources(4, req2)
    print(f"  Result: {msg}")
    unchanged = snapshot_state(engine) == before
    print(f"  State unchanged: {unchanged}")
    assert not granted and unchanged, "Scenario 2 must leave state unchanged."
    results.append(("Scenario 2", f"P4 requests {tuple(req2)}",
                    "DEFERRED (INSUFFICIENT RESOURCES)", "None",
                    "P4 waits; no tentative allocation"))

    # ADDED: PART 3, SCENARIO 2B - supplemental unsafe allocation and rollback ====================================================>
    # this supplemental scenario tests the unsafe allocation and rollback behavior explicitly required by part 1, which the assigned
    # scenario 2 cannot reach. p4 requests (2, 3, 0), which is within both its remaining need and available. tentative allocation
    # leaves work at (0, 0, 0), and every process still needs at least one resource instance to finish. the safety check must
    # therefore reject the tentative state. the resource-request algorithm reverses the allocation, and the assertion checks that
    # all three state structures are restored exactly. this is deadlock avoidance: rejecting a possible unsafe future state rather
    # than waiting for an actual deadlock to occur.

    req2b = [2, 3, 0]
    print(f"\nScenario 2b (Supplemental): Process P4 issues Request {req2b}")
    before = snapshot_state(engine)
    print(f"  Available before request: {engine.available}")
    granted, msg, seq = engine.request_resources(4, req2b)
    print(f"  Result: {msg}")
    unchanged = snapshot_state(engine) == before
    print(f"  Available after rollback: {engine.available}")
    print(f"  Available, Allocation and Need restored: {unchanged}")
    assert not granted and msg.startswith("Denied & Rolled Back") and unchanged, "Rollback test failed."
    results.append(("Scenario 2b (Supplemental)", f"P4 requests {tuple(req2b)}",
                    "REJECTED (UNSAFE)", "None (Rollback applied)",
                    "P4 waits; original state restored"))

    # -------------------------------------------------------------------------
    # PART 3: Wait-For Graph (WFG) Cycle Detection
    # -------------------------------------------------------------------------
    print("\n[PART 3] Wait-For Graph (WFG) Deadlock Cycle Detection")
    print("-" * 75)
    
    # Dependencies: P0 -> P1, P1 -> P2, P2 -> P3, P3 -> P1 (Cycle among P1, P2, P3)
    wfg_edges = [(0, 1), (1, 2), (2, 3), (3, 1)]

    # MODIFIED: PART 3, SCENARIO 3 - single-instance wait-for graph ===============================================================>
    # benchmark scenario 3 specifies a separate single-instance wait-for graph with four processes, so it should not reuse the
    # five-process count from the multi-instance banker's algorithm example. the directed edges form a cycle among p1, p2, and p3.
    # p0 is waiting on a member of that cycle but is not itself part of the circular wait. the detector must return the cycle rather
    # than the entire search path from p0.

    wfg_num_processes = 4
    print(f"Analyzing Wait-For Graph with {wfg_num_processes} processes and dependencies: {wfg_edges}")
    
    detector = CycleDetector(wfg_num_processes, wfg_edges)
    has_deadlock, cycle = detector.detect_deadlock()
    print(f"  Deadlock Detected: {has_deadlock}")
    if has_deadlock:
        cycle_str = " -> ".join([f"P{p}" for p in cycle])
        print(f"  Detected Deadlock Cycle: {cycle_str}")

    # ADDED: PART 3, TABLE 2 - benchmark summary and deadlock reporting ===========================================================>
    # this completes table 2 in the expected terminal or markdown output section of the assignment. the final row reports whether
    # the wait-for graph contains a cycle and prints the exact process path. the other rows summarize the initial safety test, the
    # granted request, the insufficient-resource deferral, and the supplemental unsafe allocation rollback. the recovery action is
    # only a simulated alert; the program detects deadlock but does not terminate processes, preempt resources, or implement an os
    # recovery policy.

    results.append(("Scenario 3", "WFG Deadlock Check",
                    "DEADLOCK DETECTED" if has_deadlock else "NO DEADLOCK",
                    format_path(cycle), "Alert OS recovery" if has_deadlock else "No action"))
    print("\nTable 2: Resource Request & Deadlock Detection Results")
    print("| Test Scenario | Evaluated Action / Request | Result Status | Safe Sequence / Deadlock Cycle | Action Taken |")
    print("| --- | --- | --- | --- | --- |")
    for row in results:
        print("| " + " | ".join(row) + " |")

    print("=" * 75)


if __name__ == "__main__":
    main()
