import random

class JWTHelper:
    @staticmethod
    def generate_otp():
        return str(random.randint(100000, 999999))

    @staticmethod
    def generate_account_number():
        return str(random.randint(1000000000, 9999999999))