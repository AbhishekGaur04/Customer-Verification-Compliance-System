import requests
import sys
import json
from datetime import datetime, timedelta
import time

class ComplianceAPITester:
    def __init__(self, base_url="https://9c89f5f5-8bdf-4028-a27e-ec48cafe6995.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_customers = []
        self.created_transactions = []
        self.created_flags = []

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, params=params)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2, default=str)[:200]}...")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API", "GET", "", 200)

    def test_create_individual_customer(self, name, email):
        """Create an individual customer"""
        success, response = self.run_test(
            f"Create Individual Customer - {name}",
            "POST",
            "customers",
            200,
            data={
                "name": name,
                "email": email,
                "customer_type": "individual"
            }
        )
        if success and 'id' in response:
            self.created_customers.append(response)
            return response['id']
        return None

    def test_create_business_customer(self, name, email):
        """Create a business customer"""
        success, response = self.run_test(
            f"Create Business Customer - {name}",
            "POST",
            "customers",
            200,
            data={
                "name": name,
                "email": email,
                "customer_type": "business"
            }
        )
        if success and 'id' in response:
            self.created_customers.append(response)
            return response['id']
        return None

    def test_get_customers(self):
        """Get all customers"""
        success, response = self.run_test("Get All Customers", "GET", "customers", 200)
        return success, response

    def test_get_customer_by_id(self, customer_id):
        """Get customer by ID"""
        success, response = self.run_test(
            f"Get Customer by ID",
            "GET",
            f"customers/{customer_id}",
            200
        )
        return success, response

    def test_create_transaction(self, customer_id, amount, lat, lon, description="Test transaction"):
        """Create a transaction"""
        success, response = self.run_test(
            f"Create Transaction - ${amount}",
            "POST",
            "transactions",
            200,
            data={
                "customer_id": customer_id,
                "amount": amount,
                "location": {"lat": lat, "lon": lon},
                "description": description
            }
        )
        if success and 'id' in response:
            self.created_transactions.append(response)
            return response['id']
        return None

    def test_get_transactions(self):
        """Get all transactions"""
        success, response = self.run_test("Get All Transactions", "GET", "transactions", 200)
        return success, response

    def test_get_compliance_flags(self):
        """Get compliance flags"""
        success, response = self.run_test("Get Compliance Flags", "GET", "compliance/flags", 200)
        return success, response

    def test_get_dashboard(self):
        """Get compliance dashboard"""
        success, response = self.run_test("Get Compliance Dashboard", "GET", "compliance/dashboard", 200)
        return success, response

    def test_suspend_customer(self, customer_id):
        """Suspend a customer"""
        success, response = self.run_test(
            f"Suspend Customer",
            "PUT",
            f"customers/{customer_id}/status",
            200,
            params={"status": "suspended"}
        )
        return success, response

    def test_resolve_flag(self, flag_id):
        """Resolve a compliance flag"""
        success, response = self.run_test(
            f"Resolve Flag",
            "PUT",
            f"compliance/flags/{flag_id}/resolve",
            200,
            data={
                "status": "resolved",
                "resolved_by": "Test Officer"
            }
        )
        return success, response

    def test_pattern_detection_high_frequency(self, customer_id):
        """Test high frequency pattern detection by creating 12+ transactions quickly"""
        print(f"\n🧪 Testing High Frequency Pattern Detection...")
        transaction_ids = []
        
        # Create 12 transactions quickly (should trigger high_frequency flag)
        for i in range(12):
            tx_id = self.test_create_transaction(
                customer_id, 
                100 + i,  # Varying amounts
                40.7128 + (i * 0.001),  # Slightly varying locations
                -74.0060 + (i * 0.001),
                f"High frequency test transaction {i+1}"
            )
            if tx_id:
                transaction_ids.append(tx_id)
            time.sleep(0.1)  # Small delay to ensure different timestamps
        
        # Check if flags were created
        time.sleep(1)  # Wait for pattern analysis
        success, flags = self.test_get_compliance_flags()
        
        high_freq_flags = [f for f in flags if f.get('flag_type') == 'high_frequency' and f.get('customer_id') == customer_id]
        if high_freq_flags:
            print(f"✅ High frequency pattern detected! Found {len(high_freq_flags)} flags")
            return True, high_freq_flags[0]['id']
        else:
            print(f"❌ High frequency pattern NOT detected")
            return False, None

    def test_pattern_detection_unusual_location(self, customer_id):
        """Test unusual location pattern detection"""
        print(f"\n🧪 Testing Unusual Location Pattern Detection...")
        
        # First, create some transactions in NYC area to establish pattern
        for i in range(3):
            self.test_create_transaction(
                customer_id,
                200 + i * 10,
                40.7128 + (i * 0.01),  # NYC area
                -74.0060 + (i * 0.01),
                f"NYC area transaction {i+1}"
            )
            time.sleep(0.2)
        
        time.sleep(1)  # Wait for profile update
        
        # Now create transaction from distant location (Los Angeles)
        tx_id = self.test_create_transaction(
            customer_id,
            500,
            34.0522,  # Los Angeles
            -118.2437,
            "Los Angeles transaction - should trigger unusual location"
        )
        
        time.sleep(1)  # Wait for pattern analysis
        success, flags = self.test_get_compliance_flags()
        
        unusual_location_flags = [f for f in flags if f.get('flag_type') == 'unusual_location' and f.get('customer_id') == customer_id]
        if unusual_location_flags:
            print(f"✅ Unusual location pattern detected! Found {len(unusual_location_flags)} flags")
            return True, unusual_location_flags[0]['id']
        else:
            print(f"❌ Unusual location pattern NOT detected")
            return False, None

    def test_pattern_detection_large_amount(self, customer_id):
        """Test large amount pattern detection"""
        print(f"\n🧪 Testing Large Amount Pattern Detection...")
        
        # First, create some normal transactions to establish average
        normal_amounts = [100, 150, 120, 180, 90]
        for i, amount in enumerate(normal_amounts):
            self.test_create_transaction(
                customer_id,
                amount,
                40.7128 + (i * 0.001),
                -74.0060 + (i * 0.001),
                f"Normal transaction {i+1}"
            )
            time.sleep(0.2)
        
        time.sleep(1)  # Wait for profile update
        
        # Now create large transaction (3x+ above average ~130)
        large_amount = 500  # Much larger than average
        tx_id = self.test_create_transaction(
            customer_id,
            large_amount,
            40.7128,
            -74.0060,
            "Large amount transaction - should trigger flag"
        )
        
        time.sleep(1)  # Wait for pattern analysis
        success, flags = self.test_get_compliance_flags()
        
        large_amount_flags = [f for f in flags if f.get('flag_type') == 'large_amount' and f.get('customer_id') == customer_id]
        if large_amount_flags:
            print(f"✅ Large amount pattern detected! Found {len(large_amount_flags)} flags")
            return True, large_amount_flags[0]['id']
        else:
            print(f"❌ Large amount pattern NOT detected")
            return False, None

def main():
    print("🚀 Starting Compliance Control Center API Tests")
    print("=" * 60)
    
    tester = ComplianceAPITester()
    
    # Test basic connectivity
    print("\n📡 Testing Basic Connectivity...")
    if not tester.test_root_endpoint()[0]:
        print("❌ Cannot connect to API. Stopping tests.")
        return 1
    
    # Test customer management
    print("\n👥 Testing Customer Management...")
    
    # Create test customers
    individual_id = tester.test_create_individual_customer("John Doe", "john.doe@example.com")
    business_id = tester.test_create_business_customer("Acme Corp", "contact@acme.com")
    pattern_test_id = tester.test_create_individual_customer("Pattern Test User", "pattern@test.com")
    
    if not all([individual_id, business_id, pattern_test_id]):
        print("❌ Failed to create test customers. Stopping tests.")
        return 1
    
    # Test customer retrieval
    tester.test_get_customers()
    tester.test_get_customer_by_id(individual_id)
    
    # Test transaction management
    print("\n💰 Testing Transaction Management...")
    
    # Create normal transactions
    tx1 = tester.test_create_transaction(individual_id, 250.50, 40.7128, -74.0060, "Coffee shop purchase")
    tx2 = tester.test_create_transaction(business_id, 1500.00, 40.7589, -73.9851, "Office supplies")
    
    tester.test_get_transactions()
    
    # Test compliance system
    print("\n🛡️ Testing Compliance System...")
    tester.test_get_compliance_flags()
    tester.test_get_dashboard()
    
    # Test pattern detection algorithms
    print("\n🔍 Testing Pattern Detection Engine...")
    
    # Test high frequency detection
    high_freq_success, high_freq_flag_id = tester.test_pattern_detection_high_frequency(pattern_test_id)
    
    # Test unusual location detection (use a different customer to avoid interference)
    location_test_id = tester.test_create_individual_customer("Location Test User", "location@test.com")
    if location_test_id:
        location_success, location_flag_id = tester.test_pattern_detection_unusual_location(location_test_id)
    else:
        location_success = False
        location_flag_id = None
    
    # Test large amount detection (use another different customer)
    amount_test_id = tester.test_create_individual_customer("Amount Test User", "amount@test.com")
    if amount_test_id:
        amount_success, amount_flag_id = tester.test_pattern_detection_large_amount(amount_test_id)
    else:
        amount_success = False
        amount_flag_id = None
    
    # Test compliance actions
    print("\n⚖️ Testing Compliance Actions...")
    
    # Test flag resolution
    if high_freq_flag_id:
        tester.test_resolve_flag(high_freq_flag_id)
    
    # Test customer suspension
    if pattern_test_id:
        tester.test_suspend_customer(pattern_test_id)
    
    # Final dashboard check
    print("\n📊 Final Dashboard Check...")
    tester.test_get_dashboard()
    
    # Print results
    print("\n" + "=" * 60)
    print(f"📊 FINAL TEST RESULTS")
    print(f"Tests passed: {tester.tests_passed}/{tester.tests_run}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    # Pattern detection summary
    print(f"\n🧪 PATTERN DETECTION RESULTS:")
    print(f"High Frequency Detection: {'✅ WORKING' if high_freq_success else '❌ FAILED'}")
    print(f"Unusual Location Detection: {'✅ WORKING' if location_success else '❌ FAILED'}")
    print(f"Large Amount Detection: {'✅ WORKING' if amount_success else '❌ FAILED'}")
    
    print(f"\n📈 Created Test Data:")
    print(f"Customers: {len(tester.created_customers)}")
    print(f"Transactions: {len(tester.created_transactions)}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())