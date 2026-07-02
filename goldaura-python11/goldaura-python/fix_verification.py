import sqlite3
def main():
	db_path = r"C:\Users\pisko\Downloads\goldaura-python11\goldaura-python\instance\goldaura.db"
	con = sqlite3.connect(db_path)
	con.row_factory = sqlite3.Row

	# Update goldaura account to verified
	con.execute("UPDATE users SET is_verified=1 WHERE username='goldaura' COLLATE NOCASE")
	con.commit()

	# Verify the update
	row = con.execute("SELECT username, is_verified, email FROM users WHERE username='goldaura'").fetchone()
	print("✓ Database Updated")
	print(f"  Username: {row['username']}")
	print(f"  Email: {row['email']}")
	print(f"  Is Verified: {row['is_verified']}")

	con.close()


if __name__ == '__main__':
	main()
