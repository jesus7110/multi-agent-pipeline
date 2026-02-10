from collections import defaultdict, deque
from typing import List, Dict, Optional

def resolve_dependencies(dependencies: List[Dict[str, str]]) -> List[str]:
    """
    Kahn's Algorithm for topological sorting
    
    Args:
        dependencies: List of {"task": "X", "depends_on": "Y"}
    
    Returns:
        Valid execution order, or raises exception if cycle detected
    """
    
    # Step 1: Build graph and in-degree count
    graph = defaultdict(list)  # task -> list of tasks that depend on it
    in_degree = defaultdict(int)  # task -> count of dependencies
    all_tasks = set()
    
    for dep in dependencies:
        task = dep["task"]
        depends_on = dep["depends_on"]
        
        all_tasks.add(task)
        all_tasks.add(depends_on)
        
        # depends_on must come before task
        graph[depends_on].append(task)
        in_degree[task] += 1
    
    # Ensure all tasks are in in_degree (even those with 0)
    for task in all_tasks:
        if task not in in_degree:
            in_degree[task] = 0
    
    # Step 2: Find all tasks with no dependencies
    queue = deque([task for task in all_tasks if in_degree[task] == 0])
    result = []
    
    # Step 3: Process tasks in order
    while queue:
        # Get a task with no dependencies
        current = queue.popleft()
        result.append(current)
        
        # Remove this task from graph (decrease in-degree of dependents)
        for dependent in graph[current]:
            in_degree[dependent] -= 1
            
            # If dependent now has no dependencies, add to queue
            if in_degree[dependent] == 0:
                queue.append(dependent)
    
    # Step 4: Check if all tasks were processed
    if len(result) != len(all_tasks):
        # Some tasks remain -> cycle detected
        remaining = [task for task in all_tasks if task not in result]
        raise ValueError(f"Cycle detected! Cannot resolve: {remaining}")
    
    return result


# Example usage
if __name__ == "__main__":
    deps = [
        {"task": "B", "depends_on": "A"},
        {"task": "C", "depends_on": "B"},
        {"task": "D", "depends_on": "B"},
        {"task": "E", "depends_on": "C"}
    ]
    
    order = resolve_dependencies(deps)
    print(f"Execution order: {order}")
    # Output: ['A', 'B', 'C', 'D', 'E'] or ['A', 'B', 'D', 'C', 'E']