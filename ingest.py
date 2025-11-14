"""
Ingest CSV files into SQLite database with proper schema, constraints, and indexes.

This script:
1. Creates SQLite database 'ecom.db'
2. Defines tables with PRIMARY KEYS, FOREIGN KEYS, and INDEXES
3. Loads data from CSV files
4. Validates referential integrity
5. Prints summary statistics
"""

import sqlite3
import pandas as pd
import os
from pathlib import Path


DB_NAME = 'ecom.db'


def create_schema(conn):
    """Create database schema with tables, constraints, and indexes."""
    cursor = conn.cursor()
    
    # Drop tables if they exist (for re-runs)
    tables = ['payments', 'order_items', 'orders', 'products', 'users']
    for table in tables:
        cursor.execute(f"DROP TABLE IF EXISTS {table}")
    
    # Create users table
    cursor.execute("""
        CREATE TABLE users (
            user_id INTEGER PRIMARY KEY,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT,
            signup_date DATE NOT NULL,
            city TEXT,
            state TEXT,
            country TEXT,
            postal_code TEXT,
            loyalty_level TEXT NOT NULL,
            is_active INTEGER NOT NULL
        )
    """)
    
    # Create products table
    cursor.execute("""
        CREATE TABLE products (
            product_id INTEGER PRIMARY KEY,
            sku TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            inventory_count INTEGER NOT NULL,
            rating REAL NOT NULL,
            created_at DATE NOT NULL
        )
    """)
    
    # Create orders table
    cursor.execute("""
        CREATE TABLE orders (
            order_id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            order_date DATE NOT NULL,
            total_amount REAL NOT NULL,
            shipping_cost REAL NOT NULL,
            order_status TEXT NOT NULL,
            shipping_address TEXT,
            billing_address TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)
    
    # Create order_items table
    cursor.execute("""
        CREATE TABLE order_items (
            order_item_id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            subtotal REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(order_id),
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        )
    """)
    
    # Create payments table
    cursor.execute("""
        CREATE TABLE payments (
            payment_id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL,
            payment_method TEXT NOT NULL,
            payment_status TEXT NOT NULL,
            payment_date DATE NOT NULL,
            amount REAL NOT NULL,
            transaction_id TEXT NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(order_id)
        )
    """)
    
    # Create indexes on foreign key columns for better query performance
    cursor.execute("CREATE INDEX idx_orders_user_id ON orders(user_id)")
    cursor.execute("CREATE INDEX idx_order_items_order_id ON order_items(order_id)")
    cursor.execute("CREATE INDEX idx_order_items_product_id ON order_items(product_id)")
    cursor.execute("CREATE INDEX idx_payments_order_id ON payments(order_id)")
    
    # Create additional useful indexes
    cursor.execute("CREATE INDEX idx_orders_order_date ON orders(order_date)")
    cursor.execute("CREATE INDEX idx_orders_order_status ON orders(order_status)")
    cursor.execute("CREATE INDEX idx_products_category ON products(category)")
    
    conn.commit()
    print("✓ Database schema created with tables, foreign keys, and indexes")


def load_csv_to_table(conn, csv_file, table_name, required_columns=None):
    """
    Load CSV file into SQLite table.
    
    Args:
        conn: SQLite connection
        csv_file: Path to CSV file
        table_name: Target table name
        required_columns: List of required column names (for validation)
    """
    if not os.path.exists(csv_file):
        raise FileNotFoundError(f"CSV file not found: {csv_file}")
    
    df = pd.read_csv(csv_file)
    
    # Validate required columns
    if required_columns:
        missing = set(required_columns) - set(df.columns)
        if missing:
            raise ValueError(f"Missing required columns in {csv_file}: {missing}")
    
    # Convert boolean columns to integers for SQLite
    if 'is_active' in df.columns:
        df['is_active'] = df['is_active'].astype(int)
    
    # Insert data
    df.to_sql(table_name, conn, if_exists='append', index=False)
    
    return len(df)


def validate_referential_integrity(conn):
    """
    Validate referential integrity constraints.
    
    Returns:
        dict: Validation results
    """
    cursor = conn.cursor()
    results = {}
    
    # Check: All orders.user_id exist in users.user_id
    cursor.execute("""
        SELECT COUNT(*) 
        FROM orders o
        LEFT JOIN users u ON o.user_id = u.user_id
        WHERE u.user_id IS NULL
    """)
    orphan_orders = cursor.fetchone()[0]
    results['orders_user_id'] = orphan_orders == 0
    
    # Check: All order_items.order_id exist in orders.order_id
    cursor.execute("""
        SELECT COUNT(*) 
        FROM order_items oi
        LEFT JOIN orders o ON oi.order_id = o.order_id
        WHERE o.order_id IS NULL
    """)
    orphan_order_items_order = cursor.fetchone()[0]
    results['order_items_order_id'] = orphan_order_items_order == 0
    
    # Check: All order_items.product_id exist in products.product_id
    cursor.execute("""
        SELECT COUNT(*) 
        FROM order_items oi
        LEFT JOIN products p ON oi.product_id = p.product_id
        WHERE p.product_id IS NULL
    """)
    orphan_order_items_product = cursor.fetchone()[0]
    results['order_items_product_id'] = orphan_order_items_product == 0
    
    # Check: All payments.order_id exist in orders.order_id
    cursor.execute("""
        SELECT COUNT(*) 
        FROM payments pay
        LEFT JOIN orders o ON pay.order_id = o.order_id
        WHERE o.order_id IS NULL
    """)
    orphan_payments = cursor.fetchone()[0]
    results['payments_order_id'] = orphan_payments == 0
    
    # Check: orders.total_amount matches sum(order_items.subtotal) + shipping_cost
    cursor.execute("""
        SELECT o.order_id, o.total_amount, o.shipping_cost,
               COALESCE(SUM(oi.subtotal), 0) as calculated_total
        FROM orders o
        LEFT JOIN order_items oi ON o.order_id = oi.order_id
        GROUP BY o.order_id, o.total_amount, o.shipping_cost
        HAVING ABS(o.total_amount - (COALESCE(SUM(oi.subtotal), 0) + o.shipping_cost)) > 0.01
    """)
    mismatched_totals = cursor.fetchall()
    results['order_totals_match'] = len(mismatched_totals) == 0
    
    return results


def print_table_summary(conn, table_name, num_rows=5):
    """Print summary and sample rows from a table."""
    cursor = conn.cursor()
    
    # Get count
    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
    count = cursor.fetchone()[0]
    
    print(f"\n{table_name.upper()}:")
    print(f"  Total rows: {count}")
    
    # Get sample rows
    cursor.execute(f"SELECT * FROM {table_name} LIMIT {num_rows}")
    columns = [description[0] for description in cursor.description]
    rows = cursor.fetchall()
    
    if rows:
        print(f"  Sample rows (first {min(num_rows, len(rows))}):")
        # Print header
        print("  " + " | ".join(f"{col[:15]:<15}" for col in columns))
        print("  " + "-" * (len(columns) * 18))
        # Print rows
        for row in rows:
            print("  " + " | ".join(f"{str(val)[:15]:<15}" for val in row))


def run_ingest():
    """Main function to run the ingestion process."""
    print("=" * 60)
    print("E-commerce Data Ingestion Pipeline")
    print("=" * 60)
    
    # Remove existing database if it exists
    if os.path.exists(DB_NAME):
        os.remove(DB_NAME)
        print(f"✓ Removed existing {DB_NAME}")
    
    # Connect to database
    conn = sqlite3.connect(DB_NAME)
    print(f"✓ Connected to {DB_NAME}")
    
    try:
        # Create schema
        create_schema(conn)
        
        # Load CSV files in order (respecting foreign key dependencies)
        print("\nLoading CSV files...")
        users_count = load_csv_to_table(
            conn, 'users.csv', 'users',
            required_columns=['user_id', 'first_name', 'last_name', 'email', 'signup_date']
        )
        print(f"  ✓ Loaded {users_count} rows into users")
        
        products_count = load_csv_to_table(
            conn, 'products.csv', 'products',
            required_columns=['product_id', 'sku', 'name', 'category', 'price']
        )
        print(f"  ✓ Loaded {products_count} rows into products")
        
        orders_count = load_csv_to_table(
            conn, 'orders.csv', 'orders',
            required_columns=['order_id', 'user_id', 'order_date', 'total_amount']
        )
        print(f"  ✓ Loaded {orders_count} rows into orders")
        
        order_items_count = load_csv_to_table(
            conn, 'order_items.csv', 'order_items',
            required_columns=['order_item_id', 'order_id', 'product_id', 'quantity', 'subtotal']
        )
        print(f"  ✓ Loaded {order_items_count} rows into order_items")
        
        payments_count = load_csv_to_table(
            conn, 'payments.csv', 'payments',
            required_columns=['payment_id', 'order_id', 'payment_method', 'payment_status', 'amount']
        )
        print(f"  ✓ Loaded {payments_count} rows into payments")
        
        # Validate referential integrity
        print("\n" + "=" * 60)
        print("Validating Referential Integrity")
        print("=" * 60)
        validation_results = validate_referential_integrity(conn)
        
        all_passed = True
        for check, passed in validation_results.items():
            status = "✓ PASS" if passed else "✗ FAIL"
            print(f"  {status}: {check}")
            if not passed:
                all_passed = False
        
        if all_passed:
            print("\n✓ All referential integrity checks PASSED")
        else:
            print("\n✗ Some referential integrity checks FAILED")
        
        # Print table summaries
        print("\n" + "=" * 60)
        print("Table Summaries")
        print("=" * 60)
        print_table_summary(conn, 'users')
        print_table_summary(conn, 'products')
        print_table_summary(conn, 'orders')
        print_table_summary(conn, 'order_items')
        print_table_summary(conn, 'payments')
        
        print("\n" + "=" * 60)
        print("Ingestion Complete!")
        print(f"Database: {DB_NAME}")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Error during ingestion: {e}")
        raise
    finally:
        conn.close()


if __name__ == '__main__':
    run_ingest()

