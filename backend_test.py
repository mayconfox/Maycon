import requests
import sys
from datetime import datetime, date
import json

class InventoryAPITester:
    def __init__(self, base_url="https://beauty-inventory-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_product_id = None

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
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if isinstance(response_data, dict) and len(str(response_data)) < 500:
                        print(f"   Response: {response_data}")
                    elif isinstance(response_data, list):
                        print(f"   Response: List with {len(response_data)} items")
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

    def test_api_connectivity(self):
        """Test basic API connectivity"""
        print("\n" + "="*50)
        print("TESTING API CONNECTIVITY")
        print("="*50)
        
        success, _ = self.run_test(
            "API Root Endpoint",
            "GET",
            "",
            200
        )
        return success

    def test_product_management(self):
        """Test product CRUD operations"""
        print("\n" + "="*50)
        print("TESTING PRODUCT MANAGEMENT")
        print("="*50)
        
        # Test creating a product
        product_data = {
            "name": "Batom Vermelho Premium",
            "category": "Cosmetics",
            "supplier": "BeautySupplier",
            "sku": "BAT001",
            "sale_price": 45.90
        }
        
        success, response = self.run_test(
            "Create Product",
            "POST",
            "products",
            200,
            data=product_data
        )
        
        if success and 'id' in response:
            self.created_product_id = response['id']
            print(f"   Created product ID: {self.created_product_id}")
        
        # Test getting all products
        success, products = self.run_test(
            "Get All Products",
            "GET",
            "products",
            200
        )
        
        if success and isinstance(products, list):
            print(f"   Found {len(products)} products")
        
        # Test getting specific product
        if self.created_product_id:
            success, product = self.run_test(
                "Get Specific Product",
                "GET",
                f"products/{self.created_product_id}",
                200
            )
            
            if success:
                print(f"   Product name: {product.get('name', 'N/A')}")
                print(f"   Initial stock: {product.get('total_quantity', 0)}")
                print(f"   Weighted avg cost: {product.get('weighted_average_cost', 0)}")
        
        return self.created_product_id is not None

    def test_purchase_management(self):
        """Test purchase/stock management with weighted average calculation"""
        print("\n" + "="*50)
        print("TESTING PURCHASE MANAGEMENT & WEIGHTED AVERAGE")
        print("="*50)
        
        if not self.created_product_id:
            print("❌ No product available for testing purchases")
            return False
        
        # First purchase batch
        purchase1_data = {
            "product_id": self.created_product_id,
            "quantity": 30,
            "purchase_price": 18.00,
            "purchase_date": str(date.today())
        }
        
        success1, _ = self.run_test(
            "First Purchase Batch (30 units @ R$18.00)",
            "POST",
            "purchases",
            200,
            data=purchase1_data
        )
        
        # Check product stats after first purchase
        if success1:
            success, product = self.run_test(
                "Check Product After First Purchase",
                "GET",
                f"products/{self.created_product_id}",
                200
            )
            
            if success:
                print(f"   Stock after first purchase: {product.get('total_quantity', 0)}")
                print(f"   Weighted avg cost: R${product.get('weighted_average_cost', 0):.2f}")
        
        # Second purchase batch
        purchase2_data = {
            "product_id": self.created_product_id,
            "quantity": 10,
            "purchase_price": 14.00,
            "purchase_date": str(date.today())
        }
        
        success2, _ = self.run_test(
            "Second Purchase Batch (10 units @ R$14.00)",
            "POST",
            "purchases",
            200,
            data=purchase2_data
        )
        
        # Check weighted average calculation
        if success2:
            success, product = self.run_test(
                "Check Weighted Average Calculation",
                "GET",
                f"products/{self.created_product_id}",
                200
            )
            
            if success:
                expected_avg = (30 * 18.00 + 10 * 14.00) / (30 + 10)  # Should be 17.00
                actual_avg = product.get('weighted_average_cost', 0)
                total_stock = product.get('total_quantity', 0)
                
                print(f"   Total stock: {total_stock} units")
                print(f"   Expected weighted avg: R${expected_avg:.2f}")
                print(f"   Actual weighted avg: R${actual_avg:.2f}")
                
                if abs(actual_avg - expected_avg) < 0.01:
                    print("✅ Weighted average calculation is correct!")
                else:
                    print("❌ Weighted average calculation is incorrect!")
        
        return success1 and success2

    def test_sales_management(self):
        """Test sales with FIFO processing"""
        print("\n" + "="*50)
        print("TESTING SALES MANAGEMENT & FIFO PROCESSING")
        print("="*50)
        
        if not self.created_product_id:
            print("❌ No product available for testing sales")
            return False
        
        # Test sale
        sale_data = {
            "product_id": self.created_product_id,
            "quantity": 5,
            "sale_price": 45.90,
            "discount": 5.00
        }
        
        success, response = self.run_test(
            "Record Sale (5 units @ R$45.90 - R$5.00 discount)",
            "POST",
            "sales",
            200,
            data=sale_data
        )
        
        if success:
            profit = response.get('profit', 0)
            print(f"   Calculated profit: R${profit:.2f}")
            
            # Expected profit calculation:
            # Final price per unit: 45.90 - 5.00 = 40.90
            # Cost per unit (FIFO - should use first batch at R$18.00): 18.00
            # Profit per unit: 40.90 - 18.00 = 22.90
            # Total profit: 22.90 * 5 = 114.50
            expected_profit = (45.90 - 5.00 - 18.00) * 5
            print(f"   Expected profit: R${expected_profit:.2f}")
            
            if abs(profit - expected_profit) < 0.01:
                print("✅ FIFO profit calculation is correct!")
            else:
                print("❌ FIFO profit calculation may be incorrect!")
        
        # Check updated stock
        success_stock, product = self.run_test(
            "Check Stock After Sale",
            "GET",
            f"products/{self.created_product_id}",
            200
        )
        
        if success_stock:
            remaining_stock = product.get('total_quantity', 0)
            print(f"   Remaining stock: {remaining_stock} units")
            # Should be 40 - 5 = 35 units
            if remaining_stock == 35:
                print("✅ Stock update is correct!")
            else:
                print("❌ Stock update may be incorrect!")
        
        # Test insufficient stock scenario
        insufficient_sale_data = {
            "product_id": self.created_product_id,
            "quantity": 100,  # More than available stock
            "sale_price": 45.90,
            "discount": 0.00
        }
        
        success_insufficient, _ = self.run_test(
            "Test Insufficient Stock Error",
            "POST",
            "sales",
            400,  # Should return 400 Bad Request
            data=insufficient_sale_data
        )
        
        if success_insufficient:
            print("✅ Insufficient stock validation works correctly!")
        
        return success and success_stock

    def test_dashboard_stats(self):
        """Test dashboard statistics"""
        print("\n" + "="*50)
        print("TESTING DASHBOARD STATISTICS")
        print("="*50)
        
        success, stats = self.run_test(
            "Get Dashboard Stats",
            "GET",
            "dashboard/stats",
            200
        )
        
        if success:
            print(f"   Total products: {stats.get('total_products', 0)}")
            print(f"   Total inventory value: R${stats.get('total_value', 0):.2f}")
            print(f"   Total revenue: R${stats.get('total_revenue', 0):.2f}")
            print(f"   Total profit: R${stats.get('total_profit', 0):.2f}")
            print(f"   Products near expiry: {stats.get('products_near_expiry', 0)}")
            print(f"   Expired products: {stats.get('expired_products', 0)}")
        
        # Test expiring products endpoint
        success_expiring, expiring = self.run_test(
            "Get Expiring Products",
            "GET",
            "dashboard/expiring-soon",
            200
        )
        
        if success_expiring:
            print(f"   Found {len(expiring) if isinstance(expiring, list) else 0} expiring products")
        
        # Test expired products endpoint
        success_expired, expired = self.run_test(
            "Get Expired Products",
            "GET",
            "dashboard/expired",
            200
        )
        
        if success_expired:
            print(f"   Found {len(expired) if isinstance(expired, list) else 0} expired products")
        
        return success and success_expiring and success_expired

    def test_sales_history(self):
        """Test sales history retrieval"""
        print("\n" + "="*50)
        print("TESTING SALES HISTORY")
        print("="*50)
        
        success, sales = self.run_test(
            "Get Sales History",
            "GET",
            "sales",
            200
        )
        
        if success and isinstance(sales, list):
            print(f"   Found {len(sales)} sales records")
            if len(sales) > 0:
                latest_sale = sales[0]  # Should be sorted by date desc
                print(f"   Latest sale profit: R${latest_sale.get('profit', 0):.2f}")
        
        return success

def main():
    print("🚀 Starting Inventory Management System API Tests")
    print("=" * 60)
    
    tester = InventoryAPITester()
    
    # Run all tests
    tests = [
        tester.test_api_connectivity,
        tester.test_product_management,
        tester.test_purchase_management,
        tester.test_sales_management,
        tester.test_dashboard_stats,
        tester.test_sales_history
    ]
    
    all_passed = True
    for test in tests:
        try:
            result = test()
            if not result:
                all_passed = False
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
            all_passed = False
    
    # Print final results
    print("\n" + "="*60)
    print("FINAL TEST RESULTS")
    print("="*60)
    print(f"Tests run: {tester.tests_run}")
    print(f"Tests passed: {tester.tests_passed}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run*100):.1f}%" if tester.tests_run > 0 else "0%")
    
    if all_passed and tester.tests_passed == tester.tests_run:
        print("🎉 ALL TESTS PASSED! Backend API is working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
        return 1

if __name__ == "__main__":
    sys.exit(main())