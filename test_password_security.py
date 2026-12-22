from app.auth.security import (
    hash_password,
    verify_password
)


password = "TestPassword@123"

hashed_password = hash_password(password)

print("Hashed password:", hashed_password)

assert hashed_password != password

print("Plain text protection: PASSED")


assert verify_password(
    password, hashed_password
) is True

print("Correct password: PASSED")


assert verify_password(
    "WrongPassword", hashed_password
) is False

print("Incorrect password: PASSED")


assert hash_password(password) != hashed_password

print("Random salt: PASSED")


assert verify_password(
    password, "invalid_hash"
) is False

print("Invalid hash handling: PASSED")


print("\nAll password security tests passed!")