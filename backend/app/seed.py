"""Create demo users and sample catalog rows. Run: python -m app.seed"""
from app.main import SessionLocal, User, Product, Sale, pwd
import os

def main():
    s=SessionLocal()
    try:
        if not s.query(User).first():
            s.add_all([
                User(username="admin",password_hash=pwd.hash(os.getenv("ADMIN_PASSWORD","Admin@12345")),role="Admin"),
                User(username="manager",password_hash=pwd.hash(os.getenv("MANAGER_PASSWORD","Manager@12345")),role="Inventory Manager"),
                User(username="analyst",password_hash=pwd.hash(os.getenv("ANALYST_PASSWORD","Analyst@12345")),role="Analyst"),
            ])
        if not s.query(Product).first():
            rows=[("NK001","Air Max Pulse","Shoes","9","Black",13995,24),("NK002","Dri-FIT Training Tee","Men's Clothing","M","Blue",2495,80),("NK003","Court Vision Low","Shoes","8","White",5695,12),("NK004","Sportswear Club Fleece Hoodie","Men's Clothing","L","Grey",4995,31),("NK005","One Luxe Leggings","Women's Clothing","S","Black",3995,7),("NK006","Pegasus Running Shoes","Running","10","Volt",11895,18),("NK007","Pro Training Backpack","Accessories","One Size","Black",3295,42),("NK008","Yoga Dri-FIT Tank","Women's Clothing","M","Pink",2795,16)]
            s.add_all([Product(sku=a,name=b,category=c,size=d,color=e,price=f,stock=g) for a,b,c,d,e,f,g in rows])
            s.add_all([Sale(sku="NK001",quantity=4,amount=55980),Sale(sku="NK002",quantity=12,amount=29940),Sale(sku="NK006",quantity=3,amount=35685)])
        s.commit()
    finally: s.close()
if __name__=="__main__": main()
