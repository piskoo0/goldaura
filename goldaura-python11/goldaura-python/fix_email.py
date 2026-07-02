import sqlite3

def main():
	db_path = r"C:\Users\pisko\Downloads\goldaura-python11\goldaura-python\instance\goldaura.db"
	con = sqlite3.connect(db_path)
	con.row_factory = sqlite3.Row

	# Update email
	con.execute("UPDATE users SET email='admin@goldaura.ma' WHERE username='goldaura'")
	con.commit()

	# Verify
	row = con.execute("SELECT username, email, is_verified FROM users WHERE username='goldaura'").fetchone()
	print("✓ Email updated")
	print(f"  Username: {row['username']}")
	print(f"  Email: {row['email']}")
	print(f"  Is Verified: {row['is_verified']}")

	con.close()


if __name__ == '__main__':
	main()
