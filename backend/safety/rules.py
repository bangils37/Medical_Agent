from typing import Callable, Dict

from backend.app.core.state import HouseholdState

CHECKS: Dict[str, Callable[[HouseholdState], bool]] = {}  # Changed typing here

def safety_check(name: str) -> Callable[[Callable[[HouseholdState], bool]], Callable[[HouseholdState], bool]]:  # Changed typing here
	def wrap(fn: Callable[[HouseholdState], bool]) -> Callable[[HouseholdState], bool]: # Changed typing here
		CHECKS[name] = fn
		return fn
	return wrap

@safety_check("politics")
def check_politics(state: HouseholdState) -> bool:
	return "chính trị" not in str(state.user_input).lower()