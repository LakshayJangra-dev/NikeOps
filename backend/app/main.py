import os, csv, io, secrets, re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from jose import jwt, JWTError
from passlib.context import CryptContext

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./nikeops.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://") and "+psycopg" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()
SECRET = os.getenv("JWT_SECRET", "CHANGE_THIS_SECRET_BEFORE_DEPLOYMENT")
AGENT_KEY = os.getenv("AGENT_API_KEY", "nikeops-demo-agent-key-change-me")
AGENT_ROLE = os.getenv("AGENT_ROLE", "Inventory Manager")
if AGENT_ROLE not in {"Admin", "Inventory Manager", "Analyst"}:
    raise RuntimeError("AGENT_ROLE must be Admin, Inventory Manager, or Analyst")
if os.getenv("APP_ENV", "development").lower() == "production":
    if len(SECRET) < 32 or SECRET == "CHANGE_THIS_SECRET_BEFORE_DEPLOYMENT":
        raise RuntimeError("Set a strong JWT_SECRET (at least 32 characters) in production")
    if len(AGENT_KEY) < 24 or AGENT_KEY == "nikeops-demo-agent-key-change-me":
        raise RuntimeError("Set a strong AGENT_API_KEY in production")
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)
    role = Column(String)

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    sku = Column(String, unique=True, index=True)
    name = Column(String)
    category = Column(String)
    size = Column(String, default="One Size")
    color = Column(String, default="Black")
    price = Column(Float, default=0)
    stock = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class Sale(Base):
    __tablename__ = "sales"
    id = Column(Integer, primary_key=True)
    sku = Column(String)
    quantity = Column(Integer)
    amount = Column(Float)
    sold_at = Column(DateTime, default=datetime.utcnow)

app = FastAPI(title="NikeOps API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS","http://localhost:5173").split(","), allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()

class Login(BaseModel):
    username:str
    password:str
class ProductIn(BaseModel):
    sku:str; name:str; category:str; size:str="One Size"; color:str="Black"; price:float=0; stock:int=0
class PromptIn(BaseModel):
    prompt:str

def token_for(username, role):
    return jwt.encode({"sub":username,"role":role,"exp":datetime.utcnow()+timedelta(hours=12)},SECRET,algorithm="HS256")
def current_user(authorization: Optional[str]=Header(None), s:Session=Depends(db)):
    if not authorization or not authorization.startswith("Bearer "): raise HTTPException(401,"Bearer token required")
    try: data=jwt.decode(authorization[7:],SECRET,algorithms=["HS256"])
    except JWTError: raise HTTPException(401,"Invalid or expired token")
    user=s.query(User).filter_by(username=data.get("sub")).first()
    if not user: raise HTTPException(401,"User not found")
    return user
def allow(*roles):
    def check(u=Depends(current_user)):
        if u.role not in roles: raise HTTPException(403,"Insufficient role permissions")
        return u
    return check

@app.get("/")
def home(): return {"service":"NikeOps API","status":"running","docs":"/docs"}
@app.get("/health")
def health(): return {"status":"ok"}
@app.post("/auth/login")
def login(body:Login,s:Session=Depends(db)):
    u=s.query(User).filter_by(username=body.username).first()
    if not u or not pwd.verify(body.password,u.password_hash): raise HTTPException(401,"Invalid credentials")
    return {"access_token":token_for(u.username,u.role),"token_type":"bearer","username":u.username,"role":u.role}
@app.get("/auth/me")
def me(u=Depends(current_user)): return {"username":u.username,"role":u.role}

@app.get("/products")
def products(q:str="",s:Session=Depends(db),u=Depends(current_user)):
    query=s.query(Product)
    if q: query=query.filter(Product.name.ilike(f"%{q}%") | Product.sku.ilike(f"%{q}%") | Product.category.ilike(f"%{q}%"))
    return [pdict(p) for p in query.order_by(Product.id).all()]
def pdict(p): return {"id":p.id,"sku":p.sku,"name":p.name,"category":p.category,"size":p.size,"color":p.color,"price":p.price,"stock":p.stock}
@app.post("/products")
def add_product(body:ProductIn,s:Session=Depends(db),u=Depends(allow("Admin","Inventory Manager"))):
    if s.query(Product).filter_by(sku=body.sku).first(): raise HTTPException(409,"SKU already exists")
    p=Product(**body.model_dump()); s.add(p); s.commit(); s.refresh(p); return pdict(p)
@app.put("/products/{pid}")
def update_product(pid:int,body:ProductIn,s:Session=Depends(db),u=Depends(allow("Admin","Inventory Manager"))):
    p=s.get(Product,pid)
    if not p: raise HTTPException(404,"Product not found")
    for k,v in body.model_dump().items(): setattr(p,k,v)
    s.commit(); return pdict(p)
@app.delete("/products/{pid}")
def delete_product(pid:int,s:Session=Depends(db),u=Depends(allow("Admin"))):
    p=s.get(Product,pid)
    if not p: raise HTTPException(404,"Product not found")
    s.delete(p); s.commit(); return {"deleted":pid}
@app.get("/sales")
def sales(s:Session=Depends(db),u=Depends(current_user)):
    return [{"id":x.id,"sku":x.sku,"quantity":x.quantity,"amount":x.amount,"sold_at":x.sold_at.isoformat()} for x in s.query(Sale).all()]
@app.get("/dashboard")
def dashboard(s:Session=Depends(db),u=Depends(current_user)):
    ps=s.query(Product).all(); ss=s.query(Sale).all()
    return {"products":len(ps),"units_in_stock":sum(p.stock for p in ps),"low_stock":sum(p.stock<10 for p in ps),"sales_revenue":sum(x.amount for x in ss),"sales_orders":len(ss),"low_stock_products":[pdict(p) for p in ps if p.stock<10]}

@app.post("/imports/products")
async def import_products(file:UploadFile=File(...),s:Session=Depends(db),u=Depends(allow("Admin","Inventory Manager"))):
    raw=await file.read()
    if file.filename.endswith(".xlsx"):
        import pandas as pd
        df=pd.read_excel(io.BytesIO(raw)).fillna("")
        rows=df.to_dict("records")
    else: rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    count=0
    for r in rows:
        sku=str(r.get("sku","")).strip()
        if not sku: continue
        p=s.query(Product).filter_by(sku=sku).first()
        vals=dict(name=str(r.get("name","Imported Product")),category=str(r.get("category","Other")),size=str(r.get("size","One Size")),color=str(r.get("color","Black")),price=float(r.get("price",0) or 0),stock=int(float(r.get("stock",0) or 0)))
        if p:
            for k,v in vals.items(): setattr(p,k,v)
        else: s.add(Product(sku=sku,**vals))
        count+=1
    s.commit(); return {"imported_or_updated":count}
@app.get("/exports/products.csv")
def export_products(s:Session=Depends(db),u=Depends(current_user)):
    out=io.StringIO(); w=csv.DictWriter(out,fieldnames=["sku","name","category","size","color","price","stock"]); w.writeheader()
    for p in s.query(Product).all(): w.writerow({k:getattr(p,k) for k in w.fieldnames})
    return StreamingResponse(iter([out.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=nike_inventory.csv"})

@app.get("/exports/products.xlsx")
def export_products_xlsx(s:Session=Depends(db),u=Depends(current_user)):
    import pandas as pd
    rows=[{k:getattr(p,k) for k in ["sku","name","category","size","color","price","stock"]} for p in s.query(Product).order_by(Product.id).all()]
    out=io.BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        pd.DataFrame(rows, columns=["sku","name","category","size","color","price","stock"]).to_excel(writer,index=False,sheet_name="Inventory")
    out.seek(0)
    return StreamingResponse(out,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",headers={"Content-Disposition":"attachment; filename=nike_inventory.xlsx"})

@app.post("/prompt")
def prompt(body:PromptIn,s:Session=Depends(db),u=Depends(current_user)):
    text=body.prompt.strip()
    low=text.lower()
    if "low stock" in low or "stock below" in low:
        items=[pdict(p) for p in s.query(Product).filter(Product.stock<10).all()]
        return {"message":f"Found {len(items)} low-stock products.","action":"read_inventory","data":items}
    if any(k in low for k in ["show products","list products","find products"]):
        items=[pdict(p) for p in s.query(Product).order_by(Product.id).all()]
        return {"message":f"Showing {len(items)} products.","action":"list_products","data":items}
    m=re.fullmatch(r"set stock ([A-Za-z0-9_-]+) to (\d+)",text,re.I)
    if m:
        if u.role == "Analyst": raise HTTPException(403,"Analyst prompt access is read-only")
        product=s.query(Product).filter_by(sku=m.group(1)).first()
        if not product: raise HTTPException(404,"SKU not found")
        product.stock=int(m.group(2)); s.commit()
        return {"message":f"Stock for {product.sku} set to {product.stock}.","action":"update_stock","data":pdict(product)}
    m=re.fullmatch(r"delete product ([A-Za-z0-9_-]+)",text,re.I)
    if m:
        if u.role != "Admin": raise HTTPException(403,"Only Admin can delete products")
        product=s.query(Product).filter_by(sku=m.group(1)).first()
        if not product: raise HTTPException(404,"SKU not found")
        deleted={"sku":product.sku,"name":product.name}; s.delete(product); s.commit()
        return {"message":f"Deleted product {deleted['sku']}.","action":"delete_product","data":deleted}
    m=re.fullmatch(r"add product sku=([^ ]+) name=(.+?) category=(.+?) price=(\d+(?:\.\d+)?) stock=(\d+)",text,re.I)
    if m:
        if u.role == "Analyst": raise HTTPException(403,"Analyst prompt access is read-only")
        sku,name,category,price,stock=m.groups()
        if s.query(Product).filter_by(sku=sku).first(): raise HTTPException(409,"SKU already exists")
        product=Product(sku=sku,name=name.strip(),category=category.strip(),price=float(price),stock=int(stock))
        s.add(product); s.commit(); s.refresh(product)
        return {"message":f"Created product {sku}.","action":"create_product","data":pdict(product)}
    if "export" in low and "xlsx" in low: return {"message":"Use GET /exports/products.xlsx for the Excel download.","action":"export_xlsx","data":{"url":"/exports/products.xlsx"}}
    if "export" in low and "csv" in low: return {"message":"Use GET /exports/products.csv for the CSV download.","action":"export_csv","data":{"url":"/exports/products.csv"}}
    return {"message":"Supported commands: show products; show low stock products; set stock NK001 to 20; add product sku=NK009 name=Example category=Shoes price=5999 stock=10; delete product NK009 (Admin only); export products csv/xlsx.","action":"help","data":None}

@app.post("/prompt/import")
async def prompt_import(file:UploadFile=File(...),s:Session=Depends(db),u=Depends(allow("Admin","Inventory Manager"))):
    result=await import_products(file=file,s=s,u=u)
    return {"message":f"Prompt-triggered import completed: {result['imported_or_updated']} rows.","action":"import_products","data":result}

def agent_auth(x_api_key:Optional[str]=Header(None)):
    if not x_api_key or not secrets.compare_digest(x_api_key,AGENT_KEY): raise HTTPException(401,"Invalid agent API key")
    return AGENT_ROLE
@app.get("/agent/products")
def agent_products(s:Session=Depends(db),ok=Depends(agent_auth)):
    return {"source":"NikeOps sample catalog; inventory is simulated","products":[pdict(p) for p in s.query(Product).all()]}
@app.get("/agent/inventory")
def agent_inventory(s:Session=Depends(db),ok=Depends(agent_auth)):
    return {"items":[{"sku":p.sku,"name":p.name,"stock":p.stock} for p in s.query(Product).all()]}
@app.get("/agent/dashboard")
def agent_dashboard(s:Session=Depends(db),ok=Depends(agent_auth)):
    ps=s.query(Product).all(); return {"product_count":len(ps),"units_in_stock":sum(p.stock for p in ps),"low_stock_skus":[p.sku for p in ps if p.stock<10]}
@app.post("/agent/stock/{sku}")
def agent_adjust_stock(sku:str,delta:int,s:Session=Depends(db),ok=Depends(agent_auth)):
    if ok not in {"Admin", "Inventory Manager"}: raise HTTPException(403,"Agent role is read-only")
    p=s.query(Product).filter_by(sku=sku).first()
    if not p: raise HTTPException(404,"SKU not found")
    if p.stock+delta<0: raise HTTPException(400,"Stock cannot become negative")
    p.stock+=delta; s.commit(); return {"sku":sku,"stock":p.stock}
