# Use PyMySQL (pure Python) as the MySQL driver so no C compiler is needed on Windows.
# Note: this folder also holds the PHP file config/db.php. Python ignores it and PHP ignores these files.
import pymysql

pymysql.install_as_MySQLdb()
