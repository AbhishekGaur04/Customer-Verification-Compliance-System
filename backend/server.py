from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timedelta
from enum import Enum
import statistics
from geopy.distance import geodesic
import asyncio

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

# Enums
class CustomerType(str, Enum):
    INDIVIDUAL = "individual"
    BUSINESS = "business"

class CustomerStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    UNDER_REVIEW = "under_review"

class FlagType(str, Enum):
    HIGH_FREQUENCY = "high_frequency"
    UNUSUAL_LOCATION = "unusual_location"
    LARGE_AMOUNT = "large_amount"
    BEHAVIOR_CHANGE = "behavior_change"

class FlagStatus(str, Enum):
    ACTIVE = "active"
    RESOLVED = "resolved"
    FALSE_POSITIVE = "false_positive"

# Models
class Customer(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    customer_type: CustomerType
    status: CustomerStatus = CustomerStatus.ACTIVE
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_transaction_date: Optional[datetime] = None
    risk_score: float = 0.0
    typical_locations: List[Dict[str, float]] = []  # [{"lat": 40.7128, "lon": -74.0060}]
    average_transaction_amount: float = 0.0
    transaction_frequency: float = 0.0  # transactions per day

class Transaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    amount: float
    location: Dict[str, float]  # {"lat": 40.7128, "lon": -74.0060}
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    description: str = ""
    is_flagged: bool = False

class ComplianceFlag(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str
    transaction_id: Optional[str] = None
    flag_type: FlagType
    status: FlagStatus = FlagStatus.ACTIVE
    severity: str = "medium"  # low, medium, high, critical
    description: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None

# Input Models
class CustomerCreate(BaseModel):
    name: str
    email: str
    customer_type: CustomerType

class TransactionCreate(BaseModel):
    customer_id: str
    amount: float
    location: Dict[str, float]
    description: str = ""

class FlagResolve(BaseModel):
    status: FlagStatus
    resolved_by: str

# Pattern Analysis Engine
class PatternAnalyzer:
    @staticmethod
    async def analyze_transaction(transaction: Transaction) -> List[ComplianceFlag]:
        """Analyze a single transaction for patterns and return flags if suspicious"""
        flags = []
        
        # Get customer and their transaction history
        customer = await db.customers.find_one({"id": transaction.customer_id})
        if not customer:
            return flags
            
        # Get recent transactions (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_transactions = await db.transactions.find({
            "customer_id": transaction.customer_id,
            "timestamp": {"$gte": thirty_days_ago}
        }).to_list(1000)
        
        # Check for high frequency (more than 10 transactions in 24 hours)
        last_24h = datetime.utcnow() - timedelta(hours=24)
        recent_24h_count = len([t for t in recent_transactions if datetime.fromisoformat(t["timestamp"].replace("Z", "+00:00")) > last_24h])
        
        if recent_24h_count > 10:
            flags.append(ComplianceFlag(
                customer_id=transaction.customer_id,
                transaction_id=transaction.id,
                flag_type=FlagType.HIGH_FREQUENCY,
                severity="high",
                description=f"High frequency: {recent_24h_count} transactions in 24 hours"
            ))
        
        # Check for unusual location
        if customer["typical_locations"]:
            min_distance = float('inf')
            for typical_loc in customer["typical_locations"]:
                distance = geodesic(
                    (typical_loc["lat"], typical_loc["lon"]),
                    (transaction.location["lat"], transaction.location["lon"])
                ).kilometers
                min_distance = min(min_distance, distance)
            
            if min_distance > 500:  # More than 500km from typical locations
                flags.append(ComplianceFlag(
                    customer_id=transaction.customer_id,
                    transaction_id=transaction.id,
                    flag_type=FlagType.UNUSUAL_LOCATION,
                    severity="medium",
                    description=f"Transaction from unusual location: {min_distance:.0f}km from typical locations"
                ))
        
        # Check for large amount (3x above average)
        if customer["average_transaction_amount"] > 0:
            if transaction.amount > customer["average_transaction_amount"] * 3:
                flags.append(ComplianceFlag(
                    customer_id=transaction.customer_id,
                    transaction_id=transaction.id,
                    flag_type=FlagType.LARGE_AMOUNT,
                    severity="high",
                    description=f"Large amount: ${transaction.amount:,.2f} (avg: ${customer['average_transaction_amount']:,.2f})"
                ))
        
        # Check for behavior change (sudden increase in transaction frequency)
        if len(recent_transactions) > 5:
            # Calculate transaction frequency over periods
            week_ago = datetime.utcnow() - timedelta(days=7)
            this_week_count = len([t for t in recent_transactions if datetime.fromisoformat(t["timestamp"].replace("Z", "+00:00")) > week_ago])
            prev_week_count = len([t for t in recent_transactions if 
                                 week_ago - timedelta(days=7) < datetime.fromisoformat(t["timestamp"].replace("Z", "+00:00")) <= week_ago])
            
            if prev_week_count > 0 and this_week_count > prev_week_count * 2:
                flags.append(ComplianceFlag(
                    customer_id=transaction.customer_id,
                    transaction_id=transaction.id,
                    flag_type=FlagType.BEHAVIOR_CHANGE,
                    severity="medium",
                    description=f"Behavior change: {this_week_count} transactions this week vs {prev_week_count} last week"
                ))
        
        return flags
    
    @staticmethod
    async def update_customer_profile(customer_id: str):
        """Update customer's behavioral profile based on transaction history"""
        # Get all customer transactions
        transactions = await db.transactions.find({"customer_id": customer_id}).to_list(1000)
        
        if not transactions:
            return
            
        # Calculate statistics
        amounts = [t["amount"] for t in transactions]
        locations = [t["location"] for t in transactions]
        
        avg_amount = statistics.mean(amounts) if amounts else 0
        
        # Calculate typical locations (cluster nearby locations)
        typical_locations = []
        location_clusters = []
        
        for loc in locations:
            added_to_cluster = False
            for cluster in location_clusters:
                cluster_center = cluster[0]
                distance = geodesic((cluster_center["lat"], cluster_center["lon"]), 
                                  (loc["lat"], loc["lon"])).kilometers
                if distance < 50:  # Within 50km
                    cluster.append(loc)
                    added_to_cluster = True
                    break
            
            if not added_to_cluster:
                location_clusters.append([loc])
        
        # Get center of largest clusters
        for cluster in sorted(location_clusters, key=len, reverse=True)[:3]:  # Top 3 clusters
            if len(cluster) >= 2:  # At least 2 transactions from this area
                avg_lat = statistics.mean([l["lat"] for l in cluster])
                avg_lon = statistics.mean([l["lon"] for l in cluster])
                typical_locations.append({"lat": avg_lat, "lon": avg_lon})
        
        # Calculate transaction frequency (transactions per day)
        if len(transactions) > 1:
            first_transaction = min(transactions, key=lambda x: x["timestamp"])
            last_transaction = max(transactions, key=lambda x: x["timestamp"])
            days_active = (datetime.fromisoformat(last_transaction["timestamp"].replace("Z", "+00:00")) - 
                          datetime.fromisoformat(first_transaction["timestamp"].replace("Z", "+00:00"))).days + 1
            frequency = len(transactions) / days_active
        else:
            frequency = 0
        
        # Update customer profile
        await db.customers.update_one(
            {"id": customer_id},
            {
                "$set": {
                    "average_transaction_amount": avg_amount,
                    "typical_locations": typical_locations,
                    "transaction_frequency": frequency,
                    "last_transaction_date": datetime.utcnow()
                }
            }
        )

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Customer Verification & Compliance System"}

# Customer routes
@api_router.post("/customers", response_model=Customer)
async def create_customer(customer_data: CustomerCreate):
    customer = Customer(**customer_data.dict())
    await db.customers.insert_one(customer.dict())
    return customer

@api_router.get("/customers", response_model=List[Customer])
async def get_customers():
    customers = await db.customers.find().to_list(1000)
    return [Customer(**customer) for customer in customers]

@api_router.get("/customers/{customer_id}", response_model=Customer)
async def get_customer(customer_id: str):
    customer = await db.customers.find_one({"id": customer_id})
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return Customer(**customer)

@api_router.put("/customers/{customer_id}/status")
async def update_customer_status(customer_id: str, status: CustomerStatus):
    result = await db.customers.update_one(
        {"id": customer_id},
        {"$set": {"status": status}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Customer not found")
    return {"message": "Customer status updated"}

# Transaction routes
@api_router.post("/transactions", response_model=Transaction)
async def create_transaction(transaction_data: TransactionCreate):
    transaction = Transaction(**transaction_data.dict())
    
    # Analyze transaction for patterns
    flags = await PatternAnalyzer.analyze_transaction(transaction)
    
    # Save transaction
    if flags:
        transaction.is_flagged = True
    await db.transactions.insert_one(transaction.dict())
    
    # Save any flags
    for flag in flags:
        await db.compliance_flags.insert_one(flag.dict())
        
        # Auto-suspend customer if critical flags
        if flag.severity == "critical":
            await db.customers.update_one(
                {"id": transaction.customer_id},
                {"$set": {"status": CustomerStatus.SUSPENDED}}
            )
    
    # Update customer profile
    await PatternAnalyzer.update_customer_profile(transaction.customer_id)
    
    return transaction

@api_router.get("/transactions", response_model=List[Transaction])
async def get_transactions(customer_id: Optional[str] = None):
    query = {"customer_id": customer_id} if customer_id else {}
    transactions = await db.transactions.find(query).sort("timestamp", -1).to_list(1000)
    return [Transaction(**transaction) for transaction in transactions]

# Compliance routes
@api_router.get("/compliance/flags", response_model=List[ComplianceFlag])
async def get_compliance_flags(status: Optional[FlagStatus] = None):
    query = {"status": status} if status else {}
    flags = await db.compliance_flags.find(query).sort("created_at", -1).to_list(1000)
    return [ComplianceFlag(**flag) for flag in flags]

@api_router.put("/compliance/flags/{flag_id}/resolve")
async def resolve_flag(flag_id: str, resolve_data: FlagResolve):
    result = await db.compliance_flags.update_one(
        {"id": flag_id},
        {
            "$set": {
                "status": resolve_data.status,
                "resolved_at": datetime.utcnow(),
                "resolved_by": resolve_data.resolved_by
            }
        }
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Flag not found")
    return {"message": "Flag resolved"}

@api_router.get("/compliance/dashboard")
async def get_compliance_dashboard():
    """Get compliance dashboard data"""
    # Get counts
    total_customers = await db.customers.count_documents({})
    active_flags = await db.compliance_flags.count_documents({"status": "active"})
    suspended_customers = await db.customers.count_documents({"status": "suspended"})
    
    # Get recent flags
    recent_flags = await db.compliance_flags.find({"status": "active"}).sort("created_at", -1).limit(10).to_list(10)
    
    # Get high-risk customers
    high_risk_customers = await db.customers.find({"risk_score": {"$gt": 0.7}}).limit(10).to_list(10)
    
    # Get flag distribution
    flag_types = await db.compliance_flags.aggregate([
        {"$match": {"status": "active"}},
        {"$group": {"_id": "$flag_type", "count": {"$sum": 1}}}
    ]).to_list(10)
    
    return {
        "summary": {
            "total_customers": total_customers,
            "active_flags": active_flags,
            "suspended_customers": suspended_customers,
            "compliance_score": max(0, 100 - (active_flags * 2))  # Simple scoring
        },
        "recent_flags": [ComplianceFlag(**flag) for flag in recent_flags],
        "high_risk_customers": [Customer(**customer) for customer in high_risk_customers],
        "flag_distribution": {item["_id"]: item["count"] for item in flag_types}
    }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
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