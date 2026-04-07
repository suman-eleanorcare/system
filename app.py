from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    jwt_required,
    get_jwt_identity,
)
from utils.jwt_helper import JWTHelper

from models.user import User
from models.account import Account
from models.transaction import Transaction

app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///bank.db"
app.config["JWT_SECRET_KEY"] = "super-secret-key"

db = SQLAlchemy(app)
jwt = JWTManager(app)

# ----------------------
# Auth Routes
# ----------------------


@app.route("/auth/send-otp", methods=["POST"])
def send_otp():
    mobile = request.json.get("mobile")

    user = User.query.filter_by(mobile=mobile).first()
    if not user:
        user = User(mobile=mobile)
        db.session.add(user)

    otp = JWTHelper.generate_otp()
    user.otp = otp
    db.session.commit()

    # Mock sending OTP
    return jsonify({"message": "OTP sent", "otp": otp})


@app.route("/auth/verify-otp", methods=["POST"])
def verify_otp():
    mobile = request.json.get("mobile")
    otp = request.json.get("otp")

    user = User.query.filter_by(mobile=mobile).first()

    if not user or user.otp != otp:
        return jsonify({"error": "Invalid OTP"}), 401

    access_token = create_access_token(identity=user.id)

    return jsonify({"access_token": access_token})


# ----------------------
# Account Routes
# ----------------------


@app.route("/accounts", methods=["POST"])
@jwt_required()
def create_account():
    user_id = get_jwt_identity()

    account = Account(
        user_id=user_id, account_number=JWTHelper.generate_account_number(), balance=0.0
    )

    db.session.add(account)
    db.session.commit()

    return jsonify(
        {"message": "Account created", "account_number": account.account_number}
    )


@app.route("/accounts", methods=["GET"])
@jwt_required()
def get_accounts():
    user_id = get_jwt_identity()

    accounts = Account.query.filter_by(user_id=user_id).all()

    return jsonify(
        [
            {"id": acc.id, "account_number": acc.account_number, "balance": acc.balance}
            for acc in accounts
        ]
    )


# ----------------------
# Transaction Routes
# ----------------------


@app.route("/transactions/deposit", methods=["POST"])
@jwt_required()
def deposit():
    data = request.json
    account_id = data.get("account_id")
    amount = data.get("amount")

    account = Account.query.get(account_id)

    if not account:
        return jsonify({"error": "Account not found"}), 404

    account.balance += amount

    txn = Transaction(account_id=account.id, type="DEPOSIT", amount=amount)

    db.session.add(txn)
    db.session.commit()

    return jsonify({"message": "Deposit successful", "balance": account.balance})


@app.route("/transactions/withdraw", methods=["POST"])
@jwt_required()
def withdraw():
    data = request.json
    account_id = data.get("account_id")
    amount = data.get("amount")

    account = Account.query.get(account_id)

    if not account:
        return jsonify({"error": "Account not found"}), 404

    if account.balance < amount:
        return jsonify({"error": "Insufficient balance"}), 400

    account.balance -= amount

    txn = Transaction(account_id=account.id, type="WITHDRAW", amount=amount)

    db.session.add(txn)
    db.session.commit()

    return jsonify({"message": "Withdraw successful", "balance": account.balance})


@app.route("/transactions/<int:account_id>", methods=["GET"])
@jwt_required()
def get_transactions(account_id):
    txns = Transaction.query.filter_by(account_id=account_id).all()

    return jsonify(
        [{"type": t.type, "amount": t.amount, "time": t.timestamp} for t in txns]
    )


# ----------------------
# Run App
# ----------------------

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
