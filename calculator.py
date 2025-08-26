from dataclasses import dataclass
from typing import Union, Optional
from enum import Enum


class PriceError(Exception):
    """Base exception for price calculation errors"""
    pass


@dataclass(frozen=True)
class Money:
    """Represents a monetary amount. Cannot be negative."""
    amount: float
    
    def __post_init__(self):
        if self.amount < 0:
            raise ValueError(f"Money amount cannot be negative: {self.amount}")
    
    def __mul__(self, other: Union[int, float]) -> 'Money':
        """Multiply money by a scalar"""
        if other < 0:
            raise ValueError(f"Cannot multiply money by negative value: {other}")
        return Money(self.amount * other)
    
    def __sub__(self, other: 'Money') -> 'Money':
        """Subtract money from money"""
        result = self.amount - other.amount
        if result < 0:
            raise ValueError(f"Money subtraction would result in negative amount")
        return Money(result)
    
    def __add__(self, other: 'Money') -> 'Money':
        """Add money to money"""
        return Money(self.amount + other.amount)
    
    def __str__(self) -> str:
        return f"${self.amount:.2f}"


@dataclass(frozen=True)
class Percentage:
    """Represents a percentage value between 0 and 100."""
    value: float
    
    def __post_init__(self):
        if not 0 <= self.value <= 100:
            raise ValueError(f"Percentage must be between 0 and 100: {self.value}")
    
    def as_decimal(self) -> float:
        """Convert percentage to decimal for calculations"""
        return self.value / 100.0
    
    def of(self, money: Money) -> Money:
        """Calculate this percentage of a money amount"""
        return Money(money.amount * self.as_decimal())


@dataclass(frozen=True)
class TaxRate:
    """Represents a tax rate as a decimal (e.g., 0.08 for 8%)"""
    rate: float
    
    def __post_init__(self):
        if self.rate < 0:
            raise ValueError(f"Tax rate cannot be negative: {self.rate}")
        if self.rate > 1:
            # Warn if it looks like percentage instead of decimal
            raise ValueError(f"Tax rate should be decimal (e.g., 0.08), not percentage: {self.rate}")
    
    def apply_to(self, money: Money) -> Money:
        """Calculate tax amount for given money"""
        return Money(money.amount * self.rate)


@dataclass(frozen=True)
class Quantity:
    """Represents a quantity of items. Must be positive."""
    count: int
    
    def __post_init__(self):
        if self.count <= 0:
            raise ValueError(f"Quantity must be positive: {self.count}")


@dataclass(frozen=True)
class Discount:
    """Represents a discount as a percentage"""
    percentage: Percentage
    
    def apply_to(self, money: Money) -> Money:
        """Apply discount to money amount, returning discounted amount"""
        discount_amount = self.percentage.of(money)
        return money - discount_amount


@dataclass(frozen=True)
class PriceCalculation:
    """Result of a price calculation with all intermediate values"""
    unit_price: Money
    quantity: Quantity
    subtotal: Money
    discount: Optional[Discount]
    discount_amount: Money
    discounted_total: Money
    tax_rate: TaxRate
    tax_amount: Money
    final_total: Money
    
    def __str__(self) -> str:
        result = []
        result.append(f"Unit price: {self.unit_price} x {self.quantity.count} = {self.subtotal}")
        if self.discount:
            result.append(f"Discount ({self.discount.percentage.value}%): -{self.discount_amount}")
            result.append(f"After discount: {self.discounted_total}")
        result.append(f"Tax ({self.tax_rate.rate * 100:.1f}%): +{self.tax_amount}")
        result.append(f"Final total: {self.final_total}")
        return "\n".join(result)


def calculate_total_price(
    unit_price: Money,
    tax_rate: TaxRate,
    discount: Optional[Discount],
    quantity: Quantity
) -> PriceCalculation:
    """
    Calculate total price with discount and tax.
    
    The calculation order is:
    1. Calculate subtotal (price * quantity)
    2. Apply discount (if any)
    3. Add tax on the discounted amount
    
    All invalid states are prevented by the type system.
    """
    # Calculate subtotal
    subtotal = unit_price * quantity.count
    
    # Apply discount if present
    if discount:
        discount_amount = discount.percentage.of(subtotal)
        discounted_total = discount.apply_to(subtotal)
    else:
        discount_amount = Money(0)
        discounted_total = subtotal
    
    # Calculate and add tax
    tax_amount = tax_rate.apply_to(discounted_total)
    final_total = discounted_total + tax_amount
    
    return PriceCalculation(
        unit_price=unit_price,
        quantity=quantity,
        subtotal=subtotal,
        discount=discount,
        discount_amount=discount_amount,
        discounted_total=discounted_total,
        tax_rate=tax_rate,
        tax_amount=tax_amount,
        final_total=final_total
    )


def main():
    """Test cases demonstrating the new API"""
    print("Test 1: Normal calculation")
    try:
        result1 = calculate_total_price(
            unit_price=Money(10.0),
            tax_rate=TaxRate(0.08),
            discount=Discount(Percentage(10.0)),
            quantity=Quantity(2)
        )
        print(result1)
        print()
    except (ValueError, PriceError) as e:
        print(f"Error: {e}\n")
    
    print("Test 2: Higher tax and discount")
    try:
        result2 = calculate_total_price(
            unit_price=Money(25.0),
            tax_rate=TaxRate(0.15),
            discount=Discount(Percentage(20.0)),
            quantity=Quantity(3)
        )
        print(result2)
        print()
    except (ValueError, PriceError) as e:
        print(f"Error: {e}\n")
    
    print("Test 3: No discount")
    try:
        result3 = calculate_total_price(
            unit_price=Money(15.0),
            tax_rate=TaxRate(0.08),
            discount=None,
            quantity=Quantity(1)
        )
        print(result3)
        print()
    except (ValueError, PriceError) as e:
        print(f"Error: {e}\n")
    
    print("Test 4: Invalid - negative price (caught at construction)")
    try:
        result4 = calculate_total_price(
            unit_price=Money(-5.0),  # This will raise immediately
            tax_rate=TaxRate(0.08),
            discount=Discount(Percentage(10.0)),
            quantity=Quantity(1)
        )
        print(result4)
    except (ValueError, PriceError) as e:
        print(f"Error: {e}\n")
    
    print("Test 5: Invalid - discount > 100% (caught at construction)")
    try:
        result5 = calculate_total_price(
            unit_price=Money(10.0),
            tax_rate=TaxRate(0.08),
            discount=Discount(Percentage(150.0)),  # This will raise immediately
            quantity=Quantity(1)
        )
        print(result5)
    except (ValueError, PriceError) as e:
        print(f"Error: {e}\n")
    
    print("Test 6: Invalid - zero quantity (caught at construction)")
    try:
        result6 = calculate_total_price(
            unit_price=Money(10.0),
            tax_rate=TaxRate(0.08),
            discount=Discount(Percentage(10.0)),
            quantity=Quantity(0)  # This will raise immediately
        )
        print(result6)
    except (ValueError, PriceError) as e:
        print(f"Error: {e}\n")


if __name__ == "__main__":
    main()