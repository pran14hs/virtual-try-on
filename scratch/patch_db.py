import sqlite3

try:
    conn = sqlite3.connect('instance/users.db')
    c = conn.cursor()
    try:
        c.execute('ALTER TABLE "order" ADD COLUMN phone_number VARCHAR(20)')
        print("Added phone_number to order")
    except Exception as e:
        print("Error 1:", e)
    
    try:
        c.execute('ALTER TABLE notification ADD COLUMN phone_number VARCHAR(20)')
        print("Added phone_number to notification")
    except Exception as e:
        print("Error 2:", e)
        
    try:
        c.execute('ALTER TABLE notification ADD COLUMN status VARCHAR(50)')
        print("Added status to notification")
    except Exception as e:
        print("Error 3:", e)
        
    conn.commit()
    conn.close()
except Exception as main_e:
    print("Main error:", main_e)
