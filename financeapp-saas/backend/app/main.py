import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional, List

import bcrypt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from pydantic import BaseModel, EmailStr
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, create_engine, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://financeapp:financeapp_dev_password@postgres:5432/financeapp")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change_me")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))
CORS_ORIGINS = [x.strip() for x in os.getenv("BACKEND_CORS_ORIGINS", "http://localhost:8080").split(",") if x.strip()]

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(30), default="user")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Transaction(Base):
    __tablename__ = "transactions"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(40), nullable=False)
    card_name: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    transaction_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class CreditCard(Base):
    __tablename__ = "credit_cards"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    due_day: Mapped[int] = mapped_column(Integer, nullable=False)
    limit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class RegisterIn(BaseModel):
    name: str
    email: EmailStr
    username: str
    password: str

class LoginIn(BaseModel):
    username: str
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

class TransactionIn(BaseModel):
    type: str
    category: str
    description: str
    amount: Decimal
    payment_method: str
    card_name: Optional[str] = None
    transaction_date: Optional[datetime] = None

class TransactionOut(BaseModel):
    id: uuid.UUID
    type: str
    category: str
    description: str
    amount: Decimal
    payment_method: str
    card_name: Optional[str]
    transaction_date: datetime

    class Config:
        from_attributes = True

class CardIn(BaseModel):
    name: str
    due_day: int
    limit_amount: Decimal = Decimal("0")

class CardOut(BaseModel):
    id: uuid.UUID
    name: str
    due_day: int
    limit_amount: Decimal
    is_active: bool

    class Config:
        from_attributes = True

class SmartParseIn(BaseModel):
    text: str

class SmartParseOut(BaseModel):
    type: str
    category: str
    description: str
    amount: Decimal
    payment_method: str
    card_name: Optional[str] = None

app = FastAPI(title="FinanceApp SaaS API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def hash_password(password: str) -> str:
    if len(password.encode("utf-8")) > 72:
        raise HTTPException(status_code=400, detail="Senha muito longa. Use até 72 bytes.")
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))

def create_token(user: User) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": str(user.id), "username": user.username, "role": user.role, "exp": expire}
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

def current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Token inválido")
    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido")
    user = db.get(User, uuid.UUID(user_id))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Usuário inválido")
    return user

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)

@app.get("/api/health")
def health():
    return {"status": "ok", "app": "FinanceApp SaaS"}

@app.post("/api/auth/register", response_model=TokenOut)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    exists = db.query(User).filter((User.email == data.email.lower()) | (User.username == data.username.lower())).first()
    if exists:
        raise HTTPException(status_code=409, detail="E-mail ou usuário já cadastrado")
    user = User(
        name=data.name.strip(),
        email=data.email.lower(),
        username=data.username.lower().strip(),
        password_hash=hash_password(data.password),
        role="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    for name, due_day in [("Nubank", 5), ("Itaú", 5), ("Santander", 10), ("Mercado Pago", 20)]:
        db.add(CreditCard(user_id=user.id, name=name, due_day=due_day, limit_amount=0))
    db.commit()
    return {"access_token": create_token(user), "user": {"name": user.name, "username": user.username, "email": user.email}}

@app.post("/api/auth/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username.lower().strip()).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos")
    return {"access_token": create_token(user), "user": {"name": user.name, "username": user.username, "email": user.email}}

@app.get("/api/me")
def me(user: User = Depends(current_user)):
    return {"id": str(user.id), "name": user.name, "username": user.username, "email": user.email, "role": user.role}

@app.get("/api/transactions", response_model=List[TransactionOut])
def list_transactions(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(Transaction).filter(Transaction.user_id == user.id).order_by(Transaction.transaction_date.desc()).all()

@app.post("/api/transactions", response_model=TransactionOut)
def create_transaction(data: TransactionIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    tx = Transaction(
        user_id=user.id,
        type=data.type,
        category=data.category,
        description=data.description,
        amount=data.amount,
        payment_method=data.payment_method,
        card_name=data.card_name,
        transaction_date=data.transaction_date or datetime.now(timezone.utc),
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx

@app.delete("/api/transactions/{transaction_id}")
def delete_transaction(transaction_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    tx = db.query(Transaction).filter(Transaction.id == transaction_id, Transaction.user_id == user.id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Lançamento não encontrado")
    db.delete(tx)
    db.commit()
    return {"deleted": True}

@app.get("/api/cards", response_model=List[CardOut])
def list_cards(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return db.query(CreditCard).filter(CreditCard.user_id == user.id).order_by(CreditCard.name.asc()).all()

@app.post("/api/cards", response_model=CardOut)
def create_card(data: CardIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    card = CreditCard(user_id=user.id, name=data.name, due_day=data.due_day, limit_amount=data.limit_amount)
    db.add(card)
    db.commit()
    db.refresh(card)
    return card

@app.get("/api/summary")
def summary(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.query(Transaction).filter(Transaction.user_id == user.id).all()
    income = sum([Decimal(r.amount) for r in rows if r.type == "entrada"], Decimal("0"))
    expense = sum([Decimal(r.amount) for r in rows if r.type == "saida"], Decimal("0"))
    by_category = {}
    for r in rows:
        if r.type == "saida":
            by_category[r.category] = by_category.get(r.category, Decimal("0")) + Decimal(r.amount)
    return {
        "income": income,
        "expense": expense,
        "balance": income - expense,
        "by_category": [{"category": k, "amount": v} for k, v in by_category.items()],
    }

def infer_category(text: str) -> str:
    t = text.lower()
    rules = [
        ("Alimentação", ["mercado", "almoço", "janta", "lanche", "pão", "pizza", "ifood", "restaurante"]),
        ("Educação", ["escola", "curso", "faculdade", "pós", "ingles", "inglês"]),
        ("Transporte", ["combustivel", "combustível", "gasolina", "uber", "99", "ônibus", "metro", "metrô"]),
        ("Saúde", ["remédio", "consulta", "exame", "farmácia", "academia"]),
        ("Moradia", ["aluguel", "condomínio", "luz", "água", "internet"]),
        ("Lazer", ["cinema", "netflix", "show", "viagem"]),
    ]
    for category, words in rules:
        if any(w in t for w in words):
            return category
    return "Outros"

def infer_payment(text: str):
    t = text.lower()
    card_name = None
    for c in ["nubank", "itau", "itaú", "santander", "mercado pago"]:
        if c in t:
            card_name = "Itaú" if c in ["itau", "itaú"] else c.title()
    if "pix" in t:
        return "PIX", card_name
    if "dinheiro" in t:
        return "Dinheiro", card_name
    if "débito" in t or "debito" in t:
        return "Débito", card_name
    if "crédito" in t or "credito" in t or card_name:
        return "Crédito", card_name
    return "PIX", card_name

@app.post("/api/smart-parse", response_model=SmartParseOut)
def smart_parse(data: SmartParseIn, user: User = Depends(current_user)):
    text = data.text.strip()
    found = re.findall(r"\d+[\.,]?\d*", text)
    if not found:
        raise HTTPException(status_code=400, detail="Não encontrei valor no texto")
    amount = Decimal(found[-1].replace(".", "").replace(",", "."))
    payment, card_name = infer_payment(text)
    tx_type = "entrada" if any(w in text.lower() for w in ["recebi", "salário", "salario", "venda", "ganhei"]) else "saida"
    category = "Receita" if tx_type == "entrada" else infer_category(text)
    return SmartParseOut(type=tx_type, category=category, description=text, amount=amount, payment_method=payment, card_name=card_name)
