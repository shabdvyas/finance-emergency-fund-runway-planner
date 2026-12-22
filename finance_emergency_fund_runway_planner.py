"""Emergency fund runway planner.

Works out how many months of essential spending a savings pot covers,
how large the target fund should be, and how fast monthly saving fills it.
"""
from dataclasses import dataclass, field


@dataclass
class Expense:
    name: str
    monthly: float
    essential: bool = True


@dataclass
class Household:
    monthly_income: float
    expenses: list = field(default_factory=list)
    current_savings: float = 0.0
    dependents: int = 0
    single_income: bool = False

    def essential_monthly(self):
        return sum(e.monthly for e in self.expenses if e.essential)

    def total_monthly(self):
        return sum(e.monthly for e in self.expenses)

    def free_cash(self):
        return self.monthly_income - self.total_monthly()


def recommended_months(household):
    """More dependents / one income means a longer safety runway."""
    months = 3
    if household.dependents >= 1:
        months += 2
    if household.dependents >= 3:
        months += 1
    if household.single_income:
        months += 3
    return months


def runway_months(household, use_essential_only=True):
    burn = household.essential_monthly() if use_essential_only else household.total_monthly()
    if burn <= 0:
        return float("inf")
    return household.current_savings / burn


def target_fund(household):
    return household.essential_monthly() * recommended_months(household)


def months_to_target(household, monthly_saving=None):
    gap = target_fund(household) - household.current_savings
    if gap <= 0:
        return 0
    saving = household.free_cash() if monthly_saving is None else monthly_saving
    if saving <= 0:
        return None
    return -(-int(gap) // int(saving))  # ceiling division


def savings_schedule(household, monthly_saving):
    """Month-by-month balance until the target is hit (capped at 10 years)."""
    target = target_fund(household)
    balance = household.current_savings
    schedule = []
    month = 0
    while balance < target and month < 120:
        month += 1
        balance += monthly_saving
        schedule.append((month, round(balance, 2),
                         round(balance / household.essential_monthly(), 1)))
    return schedule


def health_grade(household):
    covered = runway_months(household)
    goal = recommended_months(household)
    ratio = covered / goal if goal else 1
    if ratio >= 1:
        return "Strong - target runway reached"
    if ratio >= 0.6:
        return "Building - more than half way"
    if ratio >= 0.25:
        return "Fragile - keep saving steadily"
    return "Critical - prioritise this fund first"


def biggest_essentials(household, top=3):
    essentials = [e for e in household.expenses if e.essential]
    return sorted(essentials, key=lambda e: e.monthly, reverse=True)[:top]


def main():
    home = Household(
        monthly_income=90000,
        current_savings=180000,
        dependents=2,
        single_income=True,
        expenses=[
            Expense("Rent", 18000), Expense("Groceries", 14000),
            Expense("Utilities", 4500), Expense("Transport", 6000),
            Expense("School fees", 9000), Expense("Insurance", 3500),
            Expense("Eating out", 5000, essential=False),
            Expense("Streaming", 1200, essential=False),
            Expense("Shopping", 6000, essential=False),
        ],
    )
    print(f"Essential spend/month : Rs {home.essential_monthly():,.0f}")
    print(f"Total spend/month     : Rs {home.total_monthly():,.0f}")
    print(f"Free cash/month       : Rs {home.free_cash():,.0f}")
    print(f"Recommended runway    : {recommended_months(home)} months")
    print(f"Target fund           : Rs {target_fund(home):,.0f}")
    print(f"Current runway        : {runway_months(home):.1f} months (essentials)")
    print(f"Grade                 : {health_grade(home)}")
    print("\nBiggest essential costs:")
    for expense in biggest_essentials(home):
        print(f"  {expense.name:<14} Rs {expense.monthly:,.0f}")
    saving = 20000
    print(f"\nSaving Rs {saving:,}/month reaches target in "
          f"{months_to_target(home, saving)} months.")
    for month, balance, covered in savings_schedule(home, saving)[::3]:
        print(f"  month {month:>2}: Rs {balance:,.0f}  ({covered} months covered)")


if __name__ == "__main__":
    main()
