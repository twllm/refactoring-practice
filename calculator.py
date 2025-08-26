from dataclasses import dataclass
from typing import Union, Literal
from decimal import Decimal


# Domain-specific types that enforce invariants at construction
@dataclass(frozen=True)
class Price:
    """Represents a non-negative price amount."""
    value: Decimal
    
    def __post_init__(self):
        if self.value < 0:
            raise ValueError(f"Price cannot be negative: {self.value}")
    
    @classmethod
    def from_float(cls, value: float) -> 'Price':
        return cls(Decimal(str(value)))
    
    def __mul__(self, other: 'Quantity') -> 'Price':
        return Price(self.value * other.value)


@dataclass(frozen=True)
class Quantity:
    """Represents a positive integer quantity."""
    value: int
    
    def __post_init__(self):
        if self.value <= 0:
            raise ValueError(f"Quantity must be positive: {self.value}")


@dataclass(frozen=True)
class Percentage:
    """Represents a percentage between 0 and 100."""
    value: Decimal
    
    def __post_init__(self):
        if not (0 <= self.value <= 100):
            raise ValueError(f"Percentage must be between 0 and 100: {self.value}")
    
    @classmethod
    def from_float(cls, value: float) -> 'Percentage':
        return cls(Decimal(str(value)))
    
    def as_decimal_factor(self) -> Decimal:
        """Convert percentage to decimal factor (e.g., 10% -> 0.1)."""
        return self.value / 100


@dataclass(frozen=True)
class TaxRate:
    """Represents a tax rate as a percentage."""
    percentage: Percentage
    
    @classmethod
    def from_percentage(cls, value: float) -> 'TaxRate':
        return cls(Percentage.from_float(value))


@dataclass(frozen=True)
class DiscountRate:
    """Represents a discount rate as a percentage."""
    percentage: Percentage
    
    @classmethod
    def from_percentage(cls, value: float) -> 'DiscountRate':
        return cls(Percentage.from_float(value))


# Result types - make success and failure cases explicit
@dataclass(frozen=True)
class PriceCalculation:
    """Successful price calculation result."""
    subtotal: Decimal
    discount_amount: Decimal
    discounted_total: Decimal
    tax_amount: Decimal
    final_total: Decimal


@dataclass(frozen=True)
class CalculationError:
    """Error during price calculation."""
    error_type: Literal['invalid_price', 'invalid_quantity', 'invalid_tax', 'invalid_discount']
    message: str


# Input structure that groups related parameters
@dataclass(frozen=True)
class PriceCalculationRequest:
    """Request for calculating total price with all necessary parameters."""
    unit_price: Price
    quantity: Quantity
    tax_rate: TaxRate
    discount_rate: DiscountRate


def calculate_total_price(request: PriceCalculationRequest) -> PriceCalculation:
    """
    Calculate total price with tax and discount.
    
    All validation happens at type construction time, so this function
    can focus purely on the business logic without defensive checks.
    """
    # Calculate subtotal
    subtotal = request.unit_price.value * request.quantity.value
    
    # Apply discount
    discount_factor = request.discount_rate.percentage.as_decimal_factor()
    discount_amount = subtotal * discount_factor
    discounted_total = subtotal - discount_amount
    
    # Apply tax
    tax_factor = request.tax_rate.percentage.as_decimal_factor()
    tax_amount = discounted_total * tax_factor
    final_total = discounted_total + tax_amount
    
    return PriceCalculation(
        subtotal=subtotal,
        discount_amount=discount_amount,
        discounted_total=discounted_total,
        tax_amount=tax_amount,
        final_total=final_total
    )


def safe_calculate_total_price(
    price: float,
    tax_percent: float,
    discount_percent: float,
    quantity: int
) -> Union[PriceCalculation, CalculationError]:
    """
    Convenience wrapper that handles validation and returns either success or error.
    
    Note: All rates are now consistently expressed as percentages.
    """
    try:
        request = PriceCalculationRequest(
            unit_price=Price.from_float(price),
            quantity=Quantity(quantity),
            tax_rate=TaxRate.from_percentage(tax_percent),
            discount_rate=DiscountRate.from_percentage(discount_percent)
        )
        return calculate_total_price(request)
    except ValueError as e:
        # Determine error type from the exception message
        error_msg = str(e)
        if "Price" in error_msg:
            return CalculationError('invalid_price', error_msg)
        elif "Quantity" in error_msg:
            return CalculationError('invalid_quantity', error_msg)
        elif "tax" in error_msg.lower():
            return CalculationError('invalid_tax', error_msg)
        elif "discount" in error_msg.lower():
            return CalculationError('invalid_discount', error_msg)
        else:
            # Fallback for unexpected errors
            return CalculationError('invalid_price', error_msg)


def main():
    """Test cases demonstrating the refactored API."""
    
    # Test 1: Valid calculation (note: tax is now 8% instead of 0.08)
    result1 = safe_calculate_total_price(
        price=10.0,
        tax_percent=8.0,  # Now expressed as percentage
        discount_percent=10.0,
        quantity=2
    )
    
    if isinstance(result1, PriceCalculation):
        print(f"Test 1 - Total: ${result1.final_total:.2f}")
        print(f"  Subtotal: ${result1.subtotal:.2f}")
        print(f"  Discount: -${result1.discount_amount:.2f}")
        print(f"  Tax: +${result1.tax_amount:.2f}")
    else:
        print(f"Test 1 - Error: {result1.message}")
    
    # Test 2: Valid calculation
    result2 = safe_calculate_total_price(
        price=25.0,
        tax_percent=15.0,  # Now expressed as percentage
        discount_percent=20.0,
        quantity=3
    )
    
    if isinstance(result2, PriceCalculation):
        print(f"\nTest 2 - Total: ${result2.final_total:.2f}")
        print(f"  Subtotal: ${result2.subtotal:.2f}")
        print(f"  Discount: -${result2.discount_amount:.2f}")
        print(f"  Tax: +${result2.tax_amount:.2f}")
    else:
        print(f"Test 2 - Error: {result2.message}")
    
    # Test 3: Invalid price (negative)
    result3 = safe_calculate_total_price(
        price=-5.0,
        tax_percent=8.0,
        discount_percent=10.0,
        quantity=1
    )
    
    if isinstance(result3, PriceCalculation):
        print(f"\nTest 3 - Total: ${result3.final_total:.2f}")
    else:
        print(f"\nTest 3 - Error: {result3.message}")
    
    # Test 4: Example using the type-safe API directly
    print("\n--- Type-safe API example ---")
    try:
        request = PriceCalculationRequest(
            unit_price=Price.from_float(50.0),
            quantity=Quantity(5),
            tax_rate=TaxRate.from_percentage(10.0),
            discount_rate=DiscountRate.from_percentage(15.0)
        )
        result = calculate_total_price(request)
        print(f"Direct API - Total: ${result.final_total:.2f}")
    except ValueError as e:
        print(f"Direct API - Error: {e}")


if __name__ == "__main__":
    main()