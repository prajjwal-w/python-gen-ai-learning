from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationInfo,
    field_validator,
    model_validator,
)

class Side(StrEnum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(StrEnum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"

class Instrument(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid"
    )

    symbol: str
    exchange: str | None = None
    tick_size: Decimal
    lot_size: int 
    lower_band: Decimal
    upper_band: Decimal

    @field_validator("tick_size","lower_band","upper_band", mode="before")
    @classmethod
    def validate_decimal(cls, value: Any) -> Decimal:
        if isinstance(value, float):
            raise ValueError("Float values are not allowed")
        
        return Decimal(value)
    
    @field_validator("tick_size")
    @classmethod
    def validate_tick_size(cls, value: Decimal) -> Decimal:
        if value <= Decimal("0"):
            raise ValueError("Tick size must be greater than zero")
        return value

    @field_validator("lot_size")
    @classmethod
    def validate_lot_size(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Lot size must be greater than zero")
        return value

    @model_validator(mode="after")
    def validate_price_band(self) -> "Instrument":
        if self.lower_band > self.upper_band:
            raise ValueError("Lower price band cannot exceed upper price band")
        return self



class Order(BaseModel):
    model_config = ConfigDict(
        frozen = True,
        extra = "forbid"
    )

    symbol: str
    side: Side
    order_type: OrderType
    quantity: int
    price: Decimal | None = None

    @field_validator("price", mode="before")
    @classmethod
    def reject_float_price(cls, value: Any) -> Any:
        if isinstance(value, float):
            raise ValueError("Float Prices are not allowed")
        return value

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, value:int) -> int:
        if value <= 0:
            raise ValueError("Quantity must be greater than Zero")
        return value
    
    @model_validator(mode="after")
    def validate_order(self, info: ValidationInfo) -> "Order":
        context = info.context or {}
        instrument = context.get("instrument")

        if not isinstance(instrument, Instrument):
            raise ValueError("Instrument validation context is required")

        if self.symbol != instrument.symbol:
            raise ValueError("Order Symbol does not match instrument")

        # Limit order must have a price
        if self.order_type == OrderType.LIMIT and self.price is None:
            raise ValueError("Limit order requires a price")

        # Lot size validation
        if self.quantity % instrument.lot_size != 0:
            raise ValueError("Quantity must be a multiple of lot size")

        # Validate price when provided
        if self.price is not None:

            if self.price % instrument.tick_size != Decimal("0"):
                raise ValueError("Price must be a mutlipele of tick size")

            
            if not( instrument.lower_band <= self.price <= instrument.upper_band ):
                raise ValueError("Price is outside the allowed price band")

        return self



def build_order(payload: dict[str, Any], instrument: Instrument) -> Order:
    return Order.model_validate(payload, context={"instrument": instrument})