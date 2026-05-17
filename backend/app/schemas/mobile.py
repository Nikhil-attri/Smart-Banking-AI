from pydantic import BaseModel


class QRPayRequest(BaseModel):
    account_id: int
    merchant_vpa: str
    amount: float
    merchant_name: str | None = None
