import sqlite3
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

app = FastAPI()
templates = Jinja2Templates(directory="templates")


def get_db():
  conn = sqlite3.connect("northwind.db")
  conn.row_factory = sqlite3.Row
  conn.execute(
      "UPDATE Suppliers SET CompanyName = 'Mavi Göl Holding' WHERE SupplierID"
      " = 1"
  )
  conn.execute(
      "INSERT OR IGNORE INTO Categories (CategoryID, CategoryName) VALUES (8,"
      " 'Yiyecekler')"
  )
  conn.execute(
      "INSERT OR IGNORE INTO Products (ProductID, ProductName, SupplierID,"
      " CategoryID, UnitPrice, UnitsInStock, Discontinued) VALUES (13,"
      " 'Sengesir', 1, 8, 15.00, 45, 0)"
  )
  conn.execute(
      "INSERT OR IGNORE INTO Products (ProductID, ProductName, SupplierID,"
      " CategoryID, UnitPrice, UnitsInStock, Discontinued) VALUES (14,"
      " 'Lahmacun', 1, 8, 8.50, 80, 0)"
  )
    conn.execute(
      "INSERT OR IGNORE INTO Products (ProductID, ProductName, SupplierID,"
      " CategoryID, UnitPrice, UnitsInStock, Discontinued) VALUES (15,"
      " 'Elma', 1, 7, 0.01, 20000, 0)"
  )
  conn.execute(
      "INSERT OR IGNORE INTO Products (ProductID, ProductName, SupplierID,"
      " CategoryID, UnitPrice, UnitsInStock, Discontinued) VALUES (16,"
      " 'Ceviz', 1, 7, 2.00, 2000, 0)"
  )

  conn.commit()
  return conn




@app.get("/", response_class=HTMLResponse)
def ana_sayfa(request: Request, arama: str = "", kategori_id: str = ""):
  conn = get_db()

  # Özet İstatistikler
  toplam_urun = conn.execute("SELECT COUNT(*) FROM Products").fetchone()[0]
  kritik_stok = conn.execute(
      "SELECT COUNT(*) FROM Products WHERE UnitsInStock < 10"
  ).fetchone()[0]
  toplam_kategori = conn.execute(
      "SELECT COUNT(*) FROM Categories"
  ).fetchone()[0]

  # Kategoriler ve Tedarikçiler (Formlar için)
  kategoriler = conn.execute(
      "SELECT CategoryID, CategoryName FROM Categories"
  ).fetchall()
  tedarikciler = conn.execute(
      "SELECT SupplierID, CompanyName FROM Suppliers"
  ).fetchall()

  # Ürünleri JOIN ile çekme ve filtreleme
  sorgu = """
        SELECT p.ProductID, p.ProductName, p.UnitPrice, p.UnitsInStock,
               c.CategoryName, s.CompanyName
        FROM Products p
        LEFT JOIN Categories c ON p.CategoryID = c.CategoryID
        LEFT JOIN Suppliers s ON p.SupplierID = s.SupplierID
        WHERE 1=1
    """
  params = []

  if arama:
    sorgu += " AND p.ProductName LIKE ?"
    params.append(f"%{arama}%")
  if kategori_id:
    sorgu += " AND p.CategoryID = ?"
    params.append(kategori_id)

  sorgu += " ORDER BY p.ProductID DESC"
  urunler = conn.execute(sorgu, params).fetchall()
  conn.close()

  return templates.TemplateResponse(request, 
      "index.html",
      {
          "request": request,
          "urunler": urunler,
          "kategoriler": kategoriler,
          "tedarikciler": tedarikciler,
          "toplam_urun": toplam_urun,
          "kritik_stok": kritik_stok,
          "toplam_kategori": toplam_kategori,
          "secili_arama": arama,
          "secili_kategori": kategori_id,
      },
  )


@app.post("/urun-ekle")
def urun_ekle(
    product_name: str = Form(...),
    category_id: int = Form(...),
    supplier_id: int = Form(...),
    unit_price: float = Form(...),
    units_in_stock: int = Form(...),
):
  conn = get_db()
  conn.execute(
      """
        INSERT INTO Products (ProductName, CategoryID, SupplierID, UnitPrice, UnitsInStock, Discontinued)
        VALUES (?, ?, ?, ?, ?, 0)
        """,
      (product_name, category_id, supplier_id, unit_price, units_in_stock),
  )
  conn.commit()
  conn.close()
  return RedirectResponse(url="/", status_code=303)


@app.post("/stok-guncelle/{product_id}")
def stok_guncelle(product_id: int, degisim: int = Form(...)):
  conn = get_db()
  conn.execute(
      "UPDATE Products SET UnitsInStock = MAX(0, UnitsInStock + ?) WHERE"
      " ProductID = ?",
      (degisim, product_id),
  )
  conn.commit()
  conn.close()
  return RedirectResponse(url="/", status_code=303)


@app.post("/urun-sil/{product_id}")
def urun_sil(product_id: int):
  conn = get_db()
  conn.execute("DELETE FROM Products WHERE ProductID = ?", (product_id,))
  conn.commit()
  conn.close()
  return RedirectResponse(url="/", status_code=303)
