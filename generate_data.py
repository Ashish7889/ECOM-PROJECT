"""
Generate synthetic e-commerce dataset with referential integrity.

This script creates 5 CSV files:
- users.csv (50 rows)
- products.csv (50 rows)
- orders.csv (50 rows)
- order_items.csv (80-120 rows)
- payments.csv (50 rows)

All relationships are maintained and data consistency rules are enforced.
"""

import random
import pandas as pd
from faker import Faker
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

# Set seed for reproducibility
RANDOM_SEED = 42
random.seed(RANDOM_SEED)
Faker.seed(RANDOM_SEED)
fake = Faker()

# Number of records
NUM_USERS = 50
NUM_PRODUCTS = 50
NUM_ORDERS = 50
MIN_ORDER_ITEMS = 80
MAX_ORDER_ITEMS = 120
NUM_PAYMENTS = 50

# Loyalty levels
LOYALTY_LEVELS = ['Bronze', 'Silver', 'Gold', 'Platinum']

# Product categories
CATEGORIES = ['Electronics', 'Clothing', 'Home', 'Beauty', 'Books', 'Sports']

# Order statuses
ORDER_STATUSES = ['placed', 'shipped', 'delivered', 'cancelled', 'returned']

# Payment methods
PAYMENT_METHODS = ['card', 'netbanking', 'upi', 'wallet']

# Payment statuses
PAYMENT_STATUSES = ['paid', 'pending', 'failed', 'refunded']


def round_decimal(value, places=2):
    """Round decimal to specified places."""
    return float(Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def generate_users():
    """Generate users.csv with 50 rows."""
    users = []
    user_ids = list(range(1, NUM_USERS + 1))
    
    for user_id in user_ids:
        signup_date = fake.date_between(start_date='-2y', end_date='today')
        users.append({
            'user_id': user_id,
            'first_name': fake.first_name(),
            'last_name': fake.last_name(),
            'email': fake.unique.email(),
            'phone': fake.phone_number(),
            'signup_date': signup_date.strftime('%Y-%m-%d'),
            'city': fake.city(),
            'state': fake.state(),
            'country': fake.country(),
            'postal_code': fake.zipcode(),
            'loyalty_level': random.choice(LOYALTY_LEVELS),
            'is_active': random.choice([True, False])
        })
    
    df = pd.DataFrame(users)
    df.to_csv('users.csv', index=False)
    print(f"✓ Generated users.csv with {len(df)} rows")
    return user_ids


def generate_products():
    """Generate products.csv with 50 rows."""
    products = []
    product_ids = list(range(1, NUM_PRODUCTS + 1))
    
    for product_id in product_ids:
        category = random.choice(CATEGORIES)
        price = round_decimal(random.uniform(9.99, 999.99))
        created_at = fake.date_between(start_date='-1y', end_date='today')
        
        products.append({
            'product_id': product_id,
            'sku': f"SKU-{category[:3].upper()}-{product_id:04d}",
            'name': fake.catch_phrase() if category == 'Electronics' else (
                fake.color_name() + ' ' + fake.word() if category == 'Clothing' else
                fake.word().capitalize() + ' ' + fake.word() if category == 'Home' else
                fake.word().capitalize() + ' ' + fake.word() if category == 'Beauty' else
                fake.sentence(nb_words=3) if category == 'Books' else
                fake.word().capitalize() + ' Equipment'
            ),
            'category': category,
            'price': price,
            'inventory_count': random.randint(0, 500),
            'rating': round_decimal(random.uniform(0.0, 5.0), 1),
            'created_at': created_at.strftime('%Y-%m-%d')
        })
    
    df = pd.DataFrame(products)
    df.to_csv('products.csv', index=False)
    print(f"✓ Generated products.csv with {len(df)} rows")
    return product_ids, df


def generate_orders(user_ids):
    """Generate orders.csv with 50 rows, referencing valid user_ids."""
    orders = []
    order_ids = list(range(1, NUM_ORDERS + 1))
    
    for order_id in order_ids:
        user_id = random.choice(user_ids)
        order_date = fake.date_between(start_date='-1y', end_date='today')
        order_status = random.choice(ORDER_STATUSES)
        shipping_address = fake.address().replace('\n', ', ')
        billing_address = fake.address().replace('\n', ', ')
        
        # Placeholder - will be updated after order_items are generated
        orders.append({
            'order_id': order_id,
            'user_id': user_id,
            'order_date': order_date.strftime('%Y-%m-%d'),
            'total_amount': 0.0,  # Will be calculated later
            'shipping_cost': round_decimal(random.uniform(5.00, 25.00)),
            'order_status': order_status,
            'shipping_address': shipping_address,
            'billing_address': billing_address
        })
    
    df = pd.DataFrame(orders)
    df.to_csv('orders.csv', index=False)
    print(f"✓ Generated orders.csv with {len(df)} rows (total_amount will be updated)")
    return order_ids, df


def generate_order_items(order_ids, product_ids, products_df):
    """Generate order_items.csv with 80-120 rows total, ensuring referential integrity."""
    order_items = []
    order_item_id = 1
    
    # Calculate how many items per order to get total between 80-120
    total_items_needed = random.randint(MIN_ORDER_ITEMS, MAX_ORDER_ITEMS)
    items_per_order = total_items_needed // NUM_ORDERS
    remainder = total_items_needed % NUM_ORDERS
    
    for idx, order_id in enumerate(order_ids):
        # Distribute remainder items across first few orders
        num_items = items_per_order + (1 if idx < remainder else 0)
        num_items = max(1, num_items)  # At least 1 item per order
        
        for _ in range(num_items):
            product_id = random.choice(product_ids)
            product_row = products_df[products_df['product_id'] == product_id].iloc[0]
            unit_price = product_row['price']
            quantity = random.randint(1, 5)
            subtotal = round_decimal(quantity * unit_price)
            
            order_items.append({
                'order_item_id': order_item_id,
                'order_id': order_id,
                'product_id': product_id,
                'quantity': quantity,
                'unit_price': unit_price,
                'subtotal': subtotal
            })
            order_item_id += 1
    
    df = pd.DataFrame(order_items)
    df.to_csv('order_items.csv', index=False)
    print(f"✓ Generated order_items.csv with {len(df)} rows")
    return df


def update_orders_total(orders_df, order_items_df):
    """Update orders.total_amount = sum(order_items.subtotal) + shipping_cost."""
    # Calculate total per order from order_items
    order_totals = order_items_df.groupby('order_id')['subtotal'].sum().reset_index()
    order_totals.columns = ['order_id', 'items_total']
    
    # Merge with orders and calculate total_amount
    orders_df = orders_df.merge(order_totals, on='order_id', how='left')
    orders_df['items_total'] = orders_df['items_total'].fillna(0.0)
    orders_df['total_amount'] = orders_df.apply(
        lambda row: round_decimal(row['items_total'] + row['shipping_cost']),
        axis=1
    )
    orders_df = orders_df.drop('items_total', axis=1)
    
    orders_df.to_csv('orders.csv', index=False)
    print(f"✓ Updated orders.csv with calculated total_amount")
    return orders_df


def generate_payments(order_ids, orders_df):
    """Generate payments.csv with 50 rows, ensuring consistency rules."""
    payments = []
    payment_id = 1
    
    # Create payment for each order (some orders may have multiple payments)
    for order_id in order_ids:
        order_row = orders_df[orders_df['order_id'] == order_id].iloc[0]
        order_date = datetime.strptime(order_row['order_date'], '%Y-%m-%d')
        order_total = order_row['total_amount']
        order_status = order_row['order_status']
        
        payment_method = random.choice(PAYMENT_METHODS)
        payment_status = random.choice(PAYMENT_STATUSES)
        
        # Apply consistency rules
        if payment_status == 'paid':
            amount = order_total
        elif payment_status == 'pending':
            # Partial or 0
            amount = round_decimal(random.uniform(0, order_total))
        elif payment_status == 'failed':
            amount = 0.0
        elif payment_status == 'refunded':
            amount = order_total
            # Refund date must be >= order_date
            payment_date = fake.date_between(start_date=order_date, end_date='today')
        else:
            amount = round_decimal(random.uniform(0, order_total))
        
        # Set payment_date if not already set (for refunded case)
        if payment_status != 'refunded':
            payment_date = fake.date_between(start_date=order_date, end_date='today')
        
        payments.append({
            'payment_id': payment_id,
            'order_id': order_id,
            'payment_method': payment_method,
            'payment_status': payment_status,
            'payment_date': payment_date.strftime('%Y-%m-%d'),
            'amount': amount,
            'transaction_id': f"TXN-{payment_id:06d}-{random.randint(1000, 9999)}"
        })
        payment_id += 1
    
    df = pd.DataFrame(payments)
    df.to_csv('payments.csv', index=False)
    print(f"✓ Generated payments.csv with {len(df)} rows")
    return df


def main():
    """Main function to generate all CSV files."""
    print("=" * 60)
    print("Generating Synthetic E-commerce Dataset")
    print("=" * 60)
    print(f"Random seed: {RANDOM_SEED}")
    print()
    
    # Generate in order to maintain referential integrity
    user_ids = generate_users()
    product_ids, products_df = generate_products()
    order_ids, orders_df = generate_orders(user_ids)
    order_items_df = generate_order_items(order_ids, product_ids, products_df)
    orders_df = update_orders_total(orders_df, order_items_df)
    payments_df = generate_payments(order_ids, orders_df)
    
    print()
    print("=" * 60)
    print("Summary:")
    print(f"  users.csv: {len(user_ids)} rows")
    print(f"  products.csv: {len(product_ids)} rows")
    print(f"  orders.csv: {len(orders_df)} rows")
    print(f"  order_items.csv: {len(order_items_df)} rows")
    print(f"  payments.csv: {len(payments_df)} rows")
    print("=" * 60)
    print("\n✓ All CSV files generated successfully!")


if __name__ == '__main__':
    main()

