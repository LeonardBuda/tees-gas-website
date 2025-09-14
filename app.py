from flask import Flask, render_template, request, session, redirect, url_for
import os
from google.cloud import firestore
import requests
import json

app = Flask(__name__)
app.secret_key = 'super_secret_key'  # Placeholder for session

# Firestore setup (use service_account.json)
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'service_account.json'
db = firestore.Client()

# Branches with coordinates (lat, lng) - Use real from Google Maps
branches = [
    {'name': 'Etwatwa', 'address': 'Cnr Eiselen & 23rd Str, Etwatwa', 'lat': -26.1167, 'lng': 28.4667},
    {'name': 'Daveyton', 'address': 'Cnr Heald & Sigalo Str, Daveyton', 'lat': -26.15, 'lng': 28.4167},
    {'name': 'Crystal Park', 'address': 'Crystal Park Area, Benoni', 'lat': -26.1333, 'lng': 28.3667}  # Placeholder coords
]

# Products (emojis added)
products = [
    {'id': 1, 'name': '3kg Gas Cylinder 🔥', 'price': 100},
    {'id': 2, 'name': '5kg Gas Cylinder 💥', 'price': 150},
    {'id': 3, 'name': '7kg Gas Cylinder 🚀', 'price': 210},
    {'id': 4, 'name': '9kg Gas Cylinder 🌟', 'price': 280},
    {'id': 5, 'name': '19kg Gas Cylinder 💨', 'price': 570},
    {'id': 6, 'name': '48kg Gas Cylinder ⚡', 'price': 1450}
]

# Google API placeholder
GOOGLE_API_KEY = 'YOUR_GOOGLE_API_KEY'

# Telegram placeholders
TELEGRAM_TOKEN = 'YOUR_TELEGRAM_BOT_TOKEN'
TELEGRAM_CHAT_ID = 'YOUR_TELEGRAM_CHAT_ID'

@app.route('/')
def home():
    return render_template('index.html', products=products)

@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    if 'cart' not in session:
        session['cart'] = []
    session['cart'].append(product_id)
    return redirect(url_for('cart'))

@app.route('/cart')
def cart():
    cart_items = [p for p in products if p['id'] in session.get('cart', [])]
    total = sum(item['price'] for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, total=total)

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if request.method == 'POST':
        data = request.form
        user_address = data['address']
        has_empty = 'has_empty' in data
        payment = data['payment']

        # Calculate closest branch and distance fee
        user_lat, user_lng = 0, 0  # Placeholder: Use Geocoding API in real
        distances = []
        for branch in branches:
            url = f"https://maps.googleapis.com/maps/api/distancematrix/json?origins={user_lat},{user_lng}&destinations={branch['lat']},{branch['lng']}&key={GOOGLE_API_KEY}"
            resp = requests.get(url).json()  # Placeholder response handling
            dist = resp['rows'][0]['elements'][0].get('distance', {'value': 0})['value'] / 1000  # km
            distances.append((branch, dist))
        closest = min(distances, key=lambda x: x[1])
        fee = closest[1] * 5  # R5/km placeholder

        extra = 100 if not has_empty else 0  # Extra charge
        cart_items = [p for p in products if p['id'] in session.get('cart', [])]
        total = sum(item['price'] for item in cart_items) + fee + extra

        # Store order in Firestore
        order = {
            'address': user_address,
            'items': [item['name'] for item in cart_items],
            'total': total,
            'payment': payment,
            'branch': closest[0]['name'],
            'has_empty': has_empty
        }
        db.collection('orders').add(order)

        # Send to Telegram
        msg = f"New Order 🚀: {json.dumps(order)}"
        requests.get(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage?chat_id={TELEGRAM_CHAT_ID}&text={msg}")

        session.pop('cart')
        return 'Order Placed! 🎉'

    payments = ['Cash on Delivery 💵', 'Cash on Collection 💰', 'Card on Delivery 💳', 'Card on Collection 💳', 'EFT 🏦', 'Instant Payment ⚡', 'In-App (Coming Soon) 📱']
    return render_template('checkout.html', payments=payments)

if __name__ == '__main__':
    app.run(debug=True)