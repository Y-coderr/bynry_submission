from flask import jsonify
from datetime import datetime, timedelta
from sqlalchemy.sql import func

@app.route('/api/companies/<int:company_id>/alerts/low-stock', methods=['GET'])
def low_stock_alerts(company_id):
    alerts = []
    total_alerts = 0

    recent_sales_cutoff = datetime.utcnow() - timedelta(days=30)

    # Fetch all warehouses for the company
    warehouses = Warehouse.query.filter_by(company_id=company_id).all()

    for warehouse in warehouses:
        inventories = Inventory.query.filter_by(
            warehouse_id=warehouse.id
        ).all()

        for inventory in inventories:
            product = Product.query.get(inventory.product_id)

            # Determine threshold based on product type
            if product.product_type == "FAST_MOVING":
                threshold = 20
            else:
                threshold = 10

            if inventory.quantity >= threshold:
                continue

            # Check recent sales activity
            sales = db.session.query(
                func.sum(Sales.quantity),
                func.count(Sales.id)
            ).filter(
                Sales.product_id == product.id,
                Sales.warehouse_id == warehouse.id,
                Sales.sold_at >= recent_sales_cutoff
            ).first()

            total_quantity_sold = sales[0] or 0
            sales_count = sales[1]

            if sales_count == 0:
                continue

            avg_daily_sales = total_quantity_sold / 30
            days_until_stockout = (
                int(inventory.quantity / avg_daily_sales)
                if avg_daily_sales > 0 else None
            )

            # Fetch supplier info
            supplier_link = Supplier_Product.query.filter_by(
                product_id=product.id
            ).first()

            supplier = None
            if supplier_link:
                supplier = Supplier.query.get(supplier_link.supplier_id)

            alerts.append({
                "product_id": product.id,
                "product_name": product.name,
                "sku": product.sku,
                "warehouse_id": warehouse.id,
                "warehouse_name": warehouse.name,
                "current_stock": inventory.quantity,
                "threshold": threshold,
                "days_until_stockout": days_until_stockout,
                "supplier": {
                    "id": supplier.id,
                    "name": supplier.name,
                    "contact_email": supplier.contact_email
                } if supplier else None
            })

            total_alerts += 1

    return jsonify({
        "alerts": alerts,
        "total_alerts": total_alerts
    }), 200
