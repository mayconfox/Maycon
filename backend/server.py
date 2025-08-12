from fastapi import FastAPI, APIRouter, File, UploadFile, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, date
import aiofiles
from decimal import Decimal


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Create upload directory
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


# Define Models
class Product(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    barcode: Optional[str] = None
    category: str  # "Cosmetics" or "Fitness Fashion"
    supplier: str
    sku: str
    size: Optional[str] = None
    image_url: Optional[str] = None
    total_quantity: int = 0
    weighted_average_cost: float = 0.0
    sale_price: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class ProductCreate(BaseModel):
    name: str
    barcode: Optional[str] = None
    category: str
    supplier: str
    sku: str
    size: Optional[str] = None
    image_url: Optional[str] = None
    sale_price: float = 0.0

class ProductBatch(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    quantity: int
    purchase_price: float
    expiration_date: Optional[datetime.date] = None
    purchase_date: datetime.date = Field(default_factory=datetime.date.today)
    remaining_quantity: int  # Will be same as quantity initially

class BatchCreate(BaseModel):
    product_id: str
    quantity: int
    purchase_price: float
    expiration_date: Optional[datetime.date] = None
    purchase_date: Optional[datetime.date] = None

class Sale(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    quantity: int
    sale_price: float
    discount: float = 0.0  # Discount amount in R$
    final_price: float  # sale_price - discount
    cost_per_unit: float  # weighted average cost at time of sale
    profit: float  # (final_price - cost_per_unit) * quantity
    sale_date: datetime = Field(default_factory=datetime.utcnow)

class SaleCreate(BaseModel):
    product_id: str
    quantity: int
    sale_price: float
    discount: float = 0.0

class InventoryStats(BaseModel):
    total_products: int
    total_value: float
    products_near_expiry: int
    expired_products: int
    total_revenue: float
    total_profit: float


# Utility functions
async def calculate_weighted_average_cost(product_id: str):
    """Calculate weighted average cost for a product based on all batches"""
    batches = await db.product_batches.find({"product_id": product_id, "remaining_quantity": {"$gt": 0}}).to_list(1000)
    
    if not batches:
        return 0.0
    
    total_cost = sum(batch["purchase_price"] * batch["remaining_quantity"] for batch in batches)
    total_quantity = sum(batch["remaining_quantity"] for batch in batches)
    
    return total_cost / total_quantity if total_quantity > 0 else 0.0

async def update_product_stats(product_id: str):
    """Update product's total quantity and weighted average cost"""
    # Calculate total remaining quantity
    batches = await db.product_batches.find({"product_id": product_id}).to_list(1000)
    total_quantity = sum(batch["remaining_quantity"] for batch in batches)
    
    # Calculate weighted average cost
    weighted_avg_cost = await calculate_weighted_average_cost(product_id)
    
    # Update product
    await db.products.update_one(
        {"id": product_id},
        {
            "$set": {
                "total_quantity": total_quantity,
                "weighted_average_cost": weighted_avg_cost,
                "updated_at": datetime.utcnow()
            }
        }
    )

async def process_sale_fifo(product_id: str, quantity: int):
    """Process sale using FIFO method and return weighted average cost"""
    # Get batches ordered by purchase_date (FIFO)
    batches = await db.product_batches.find(
        {"product_id": product_id, "remaining_quantity": {"$gt": 0}}
    ).sort("purchase_date", 1).to_list(1000)
    
    remaining_to_sell = quantity
    total_cost = 0.0
    
    for batch in batches:
        if remaining_to_sell <= 0:
            break
            
        sell_from_batch = min(remaining_to_sell, batch["remaining_quantity"])
        total_cost += sell_from_batch * batch["purchase_price"]
        
        # Update batch
        new_remaining = batch["remaining_quantity"] - sell_from_batch
        await db.product_batches.update_one(
            {"id": batch["id"]},
            {"$set": {"remaining_quantity": new_remaining}}
        )
        
        remaining_to_sell -= sell_from_batch
    
    return total_cost / quantity if quantity > 0 else 0.0


# API Routes
@api_router.get("/")
async def root():
    return {"message": "Inventory Management System API"}

# Product routes
@api_router.post("/products", response_model=Product)
async def create_product(product: ProductCreate):
    product_dict = product.dict()
    product_obj = Product(**product_dict)
    await db.products.insert_one(product_obj.dict())
    return product_obj

@api_router.get("/products", response_model=List[Product])
async def get_products():
    products = await db.products.find().to_list(1000)
    return [Product(**product) for product in products]

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str):
    product = await db.products.find_one({"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return Product(**product)

@api_router.get("/products/barcode/{barcode}", response_model=Product)
async def get_product_by_barcode(barcode: str):
    product = await db.products.find_one({"barcode": barcode})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return Product(**product)

# Purchase (Batch) routes
@api_router.post("/purchases")
async def add_purchase(batch: BatchCreate):
    # Validate product exists
    product = await db.products.find_one({"id": batch.product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    batch_dict = batch.dict()
    if not batch_dict.get("purchase_date"):
        batch_dict["purchase_date"] = datetime.date.today()
    
    batch_dict["remaining_quantity"] = batch_dict["quantity"]
    batch_obj = ProductBatch(**batch_dict)
    
    await db.product_batches.insert_one(batch_obj.dict())
    await update_product_stats(batch.product_id)
    
    return {"message": "Purchase recorded successfully", "batch_id": batch_obj.id}

@api_router.get("/purchases/{product_id}")
async def get_product_batches(product_id: str):
    batches = await db.product_batches.find({"product_id": product_id}).to_list(1000)
    return [ProductBatch(**batch) for batch in batches]

# Sales routes
@api_router.post("/sales")
async def record_sale(sale: SaleCreate):
    # Validate product exists and has sufficient stock
    product = await db.products.find_one({"id": sale.product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    if product["total_quantity"] < sale.quantity:
        raise HTTPException(status_code=400, detail="Insufficient stock")
    
    # Calculate cost per unit using FIFO
    cost_per_unit = await process_sale_fifo(sale.product_id, sale.quantity)
    
    # Calculate final price and profit
    final_price = sale.sale_price - sale.discount
    profit = (final_price - cost_per_unit) * sale.quantity
    
    sale_dict = sale.dict()
    sale_dict.update({
        "final_price": final_price,
        "cost_per_unit": cost_per_unit,
        "profit": profit
    })
    
    sale_obj = Sale(**sale_dict)
    await db.sales.insert_one(sale_obj.dict())
    
    # Update product stats
    await update_product_stats(sale.product_id)
    
    return {"message": "Sale recorded successfully", "sale_id": sale_obj.id, "profit": profit}

@api_router.get("/sales", response_model=List[Sale])
async def get_sales():
    sales = await db.sales.find().sort("sale_date", -1).to_list(1000)
    return [Sale(**sale) for sale in sales]

# Dashboard routes
@api_router.get("/dashboard/stats", response_model=InventoryStats)
async def get_dashboard_stats():
    # Count total products
    total_products = await db.products.count_documents({})
    
    # Calculate total inventory value
    products = await db.products.find().to_list(1000)
    total_value = sum(p["total_quantity"] * p["weighted_average_cost"] for p in products)
    
    # Count products near expiry (next 6 months)
    six_months_from_now = datetime.date.today().replace(month=datetime.date.today().month + 6 if datetime.date.today().month <= 6 else datetime.date.today().month - 6)
    
    batches_near_expiry = await db.product_batches.find({
        "expiration_date": {"$lte": six_months_from_now, "$gte": datetime.date.today()},
        "remaining_quantity": {"$gt": 0}
    }).to_list(1000)
    products_near_expiry = len(set(batch["product_id"] for batch in batches_near_expiry))
    
    # Count expired products
    expired_batches = await db.product_batches.find({
        "expiration_date": {"$lt": datetime.date.today()},
        "remaining_quantity": {"$gt": 0}
    }).to_list(1000)
    expired_products = len(set(batch["product_id"] for batch in expired_batches))
    
    # Calculate total revenue and profit
    sales = await db.sales.find().to_list(1000)
    total_revenue = sum(sale["final_price"] * sale["quantity"] for sale in sales)
    total_profit = sum(sale["profit"] for sale in sales)
    
    return InventoryStats(
        total_products=total_products,
        total_value=total_value,
        products_near_expiry=products_near_expiry,
        expired_products=expired_products,
        total_revenue=total_revenue,
        total_profit=total_profit
    )

@api_router.get("/dashboard/expiring-soon")
async def get_expiring_products():
    six_months_from_now = datetime.date.today().replace(month=datetime.date.today().month + 6 if datetime.date.today().month <= 6 else datetime.date.today().month - 6)
    
    batches = await db.product_batches.find({
        "expiration_date": {"$lte": six_months_from_now, "$gte": datetime.date.today()},
        "remaining_quantity": {"$gt": 0}
    }).sort("expiration_date", 1).to_list(1000)
    
    # Get product details for each batch
    result = []
    for batch in batches:
        product = await db.products.find_one({"id": batch["product_id"]})
        if product:
            result.append({
                "product": Product(**product),
                "batch": ProductBatch(**batch),
                "days_until_expiry": (batch["expiration_date"] - datetime.date.today()).days
            })
    
    return result

@api_router.get("/dashboard/expired")
async def get_expired_products():
    batches = await db.product_batches.find({
        "expiration_date": {"$lt": datetime.date.today()},
        "remaining_quantity": {"$gt": 0}
    }).sort("expiration_date", 1).to_list(1000)
    
    result = []
    for batch in batches:
        product = await db.products.find_one({"id": batch["product_id"]})
        if product:
            result.append({
                "product": Product(**product),
                "batch": ProductBatch(**batch),
                "days_expired": (datetime.date.today() - batch["expiration_date"]).days
            })
    
    return result

# File upload route
@api_router.post("/upload-image")
async def upload_image(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")
    
    # Generate unique filename
    file_extension = file.filename.split(".")[-1]
    filename = f"{uuid.uuid4()}.{file_extension}"
    file_path = UPLOAD_DIR / filename
    
    # Save file
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    # Return URL (assuming files will be served from /uploads/)
    image_url = f"/uploads/{filename}"
    return {"image_url": image_url}


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()