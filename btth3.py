from fastapi import FastAPI, HTTPException, Query, status
from fastapi.responses import Response
from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional
from datetime import date

app = FastAPI()


class DeskStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    MAINTENANCE = "MAINTENANCE"


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


desks = [
    {
        "id": 1,
        "desk_number": "DSK-A-01",
        "zone": "Zone A - Quiet Space",
        "price_per_day": 150000.0,
        "status": "AVAILABLE"
    },
    {
        "id": 2,
        "desk_number": "DSK-B-02",
        "zone": "Zone B - Creative",
        "price_per_day": 200000.0,
        "status": "AVAILABLE"
    },
    {
        "id": 3,
        "desk_number": "DSK-C-03",
        "zone": "Zone C - Panoramic",
        "price_per_day": 250000.0,
        "status": "MAINTENANCE"
    }
]

bookings = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID"
    }
]


class DeskCreate(BaseModel):
    desk_number: str
    zone: str
    price_per_day: float = Field(..., gt=0)
    status: DeskStatus


class BookingCreate(BaseModel):
    desk_id: int
    customer_name: str
    booking_date: date
    payment_status: PaymentStatus


def get_desk(desk_id: int):
    for desk in desks:
        if desk["id"] == desk_id:
            return desk
    return None


@app.post("/desks", status_code=status.HTTP_201_CREATED)
def create_desk(desk: DeskCreate):

    for d in desks:
        if d["desk_number"].lower() == desk.desk_number.lower():
            raise HTTPException(
                status_code=400,
                detail="Desk number already exists"
            )

    new_desk = desk.model_dump()
    new_desk["id"] = max(d["id"] for d in desks) + 1 if desks else 1

    desks.append(new_desk)

    return new_desk


@app.get("/desks")
def get_desks(
    zone_keyword: Optional[str] = None,
    max_price: Optional[float] = None,
    status_filter: Optional[DeskStatus] = Query(None, alias="status")
):

    result = desks

    if zone_keyword:
        result = [
            d for d in result
            if zone_keyword.lower() in d["zone"].lower()
        ]

    if max_price is not None:
        result = [
            d for d in result
            if d["price_per_day"] <= max_price
        ]

    if status_filter:
        result = [
            d for d in result
            if d["status"] == status_filter
        ]

    return result


@app.get("/desks/{desk_id}")
def get_desk_detail(desk_id: int):

    desk = get_desk(desk_id)

    if not desk:
        raise HTTPException(
            status_code=404,
            detail="Desk not found"
        )

    return desk


@app.put("/desks/{desk_id}")
def update_desk(desk_id: int, data: DeskCreate):

    desk = get_desk(desk_id)

    if not desk:
        raise HTTPException(
            status_code=404,
            detail="Desk not found"
        )

    for d in desks:
        if d["id"] != desk_id and d["desk_number"].lower() == data.desk_number.lower():
            raise HTTPException(
                status_code=400,
                detail="Desk number already exists"
            )

    desk.update(data.model_dump())

    return desk


@app.delete("/desks/{desk_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_desk(desk_id: int):

    desk = get_desk(desk_id)

    if not desk:
        raise HTTPException(
            status_code=404,
            detail="Desk not found"
        )

    desks.remove(desk)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/bookings", status_code=status.HTTP_201_CREATED)
def create_booking(booking: BookingCreate):

    desk = get_desk(booking.desk_id)

    if not desk:
        raise HTTPException(
            status_code=404,
            detail="Desk not found"
        )

    if desk["status"] != "AVAILABLE":
        raise HTTPException(
            status_code=400,
            detail="Desk is not available"
        )

    for b in bookings:
        if (
            b["desk_id"] == booking.desk_id
            and b["booking_date"] == str(booking.booking_date)
        ):
            raise HTTPException(
                status_code=400,
                detail="Desk already booked for this date"
            )

    new_booking = booking.model_dump()
    new_booking["id"] = max(b["id"] for b in bookings) + 1 if bookings else 1
    new_booking["booking_date"] = str(new_booking["booking_date"])
    new_booking["payment_status"] = new_booking["payment_status"].value

    bookings.append(new_booking)

    return new_booking


@app.get("/bookings")
def get_bookings():
    return bookings