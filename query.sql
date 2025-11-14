-- Multi-table JOIN query for e-commerce analytics
-- This query joins users, orders, order_items, products, and payments
-- Returns one row per order_item with order-level and payment information

SELECT 
    u.user_id,
    u.first_name,
    u.last_name,
    u.email,
    o.order_id,
    o.order_date,
    p.product_id,
    p.name AS product_name,
    p.category,
    oi.quantity,
    oi.unit_price,
    oi.subtotal,
    o.shipping_cost,
    -- Calculate order_total using window function (sum of all items + shipping per order)
    SUM(oi.subtotal) OVER (PARTITION BY o.order_id) + o.shipping_cost AS order_total,
    pay.payment_status,
    pay.payment_method,
    pay.payment_date,
    pay.amount AS payment_amount
FROM 
    users u
    INNER JOIN orders o ON u.user_id = o.user_id
    INNER JOIN order_items oi ON o.order_id = oi.order_id
    INNER JOIN products p ON oi.product_id = p.product_id
    LEFT JOIN payments pay ON o.order_id = pay.order_id
ORDER BY 
    o.order_date DESC,
    o.order_id,
    oi.order_item_id
LIMIT 200;

