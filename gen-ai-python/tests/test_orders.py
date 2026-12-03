from decimal import Decimal

import pytest
from pydantic import ValidationError

from orders import Instrument, build_order

def test_create_equity_instrument() -> None:
    instrument = Instrument(
        symbol="HRBK",
        exchange="NSE",
        tick_size=Decimal("0.05"),
        lot_size=1,
        lower_band=Decimal("50.00"),
        upper_band=Decimal("70.00"),
    )

    assert instrument.symbol == "HRBK"
    assert instrument.tick_size == Decimal("0.05")
    assert instrument.lot_size == 1


@pytest.fixture
def equity() -> Instrument:
    return Instrument(
        symbol="HRBK",
        exchange="NSE",
        lot_size=1,
        tick_size=Decimal("0.05"),
        lower_band=Decimal("50.00"),
        upper_band=Decimal("74.90"),
    )

@pytest.fixture
def future() -> Instrument:
    return Instrument(
        symbol="NMBS26JULFUT",
        exchange="NSE",
        lot_size=6400,
        tick_size=Decimal("0.10"),
        lower_band=Decimal("105.60"),
        upper_band=Decimal("129.00"),
    )


@pytest.mark.parametrize(
    ("instrument_name", "price"),
    [
        ("equity", "62.43"),
        ("equity", "62.47"),
        ("future", "117.35"),
        ("future", "117.36"),
    ],
)


def test_invalid_tick_size(
    request: pytest.FixtureRequest,
    instrument_name: str,
    price: str,
) -> None:
    instrument = request.getfixturevalue(instrument_name)

    with pytest.raises(ValidationError):
        build_order(
            {
                "symbol": instrument.symbol,
                "side": "BUY",
                "order_type":"LIMIT",
                "quantity": "6400" if instrument_name == "future" else "10",
                "price": price,
            },
            instrument,
        )


@pytest.mark.parametrize(
    "quantity", ["6399","6401","12801"],
)

def test_invalid_future_lot_size(
    future: Instrument,
    quantity: str,
) -> None:
   with pytest.raises(ValidationError):
    build_order(
        {
            "symbol": future.symbol,
            "side": "BUY",
            "order_type": "LIMIT",
            "quantity": quantity,
            "price": "117.30",
        },
        future,
    )


@pytest.mark.parametrize(
    "price",
    ["49.95", "74.95"],
)
def test_price_outside_equity_band(
    equity: Instrument,
    price: str,
) -> None:
   with pytest.raises(ValidationError):
    build_order(
        {
            "symbol": equity.symbol,
            "side": "BUY",
            "order_type": "LIMIT",
            "quantity": "10",
            "price": price,
        },
        equity,
    )



@pytest.mark.parametrize(
    "price",
    ["50.00", "74.90"],
)
def test_price_band_edges_are_valid(
    equity: Instrument,
    price: str,
) -> None:
    order = build_order(
        {
            "symbol": equity.symbol,
            "side": "BUY",
            "order_type": "LIMIT",
            "quantity": "10",
            "price": price,
        },
        equity,
    )

    assert order.price == Decimal(price)

def test_limit_order_requires_price(equity: Instrument) -> None:
    with pytest.raises(ValidationError):
        build_order(
            {
                "symbol": equity.symbol,
                "side": "BUY",
                "order_type": "LIMIT",
                "quantity": "10",
            },
            equity,
        )


def test_market_order_without_price(equity: Instrument) -> None:
    order = build_order(
        {
            "symbol": equity.symbol,
            "side": "BUY",
            "order_type": "MARKET",
            "quantity": "10",
        },
        equity,
    )

    assert order.price is None



def test_price_is_decimal(equity: Instrument) -> None:
    order = build_order(
        {
            "symbol": equity.symbol,
            "side": "BUY",
            "order_type": "LIMIT",
            "quantity": "10",
            "price": "62.45",
        },
        equity,
    )

    assert isinstance(order.price, Decimal)
    assert order.price == Decimal("62.45")


def test_float_price_is_rejected(equity: Instrument) -> None:
    with pytest.raises(ValidationError):
        build_order(
            {
                "symbol": equity.symbol,
                "side": "BUY",
                "order_type": "LIMIT",
                "quantity": "10",
                "price": 62.45,
            },
            equity,
        )
