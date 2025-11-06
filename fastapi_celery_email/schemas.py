from pydantic import BaseModel, EmailStr


class EmailItem(BaseModel):
    to: EmailStr
    subject: str
    body: str


class BatchRequest(BaseModel):
    emails: list[EmailItem]
