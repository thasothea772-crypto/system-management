from pathlib import Path
import matplotlib
matplotlib.use("Agg")  # សម្រាប់ server/API កុំឱ្យបើក GUI window
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
INVENTORY_FILE = BASE_DIR / "cars_inventory.csv"
EXPORTS_FILE = BASE_DIR / "cars_exports.csv"
CHART_FILE = BASE_DIR / "total_price_by_brand.png"

DEFAULT_DATA1 = {
    "ID": [1, 2, 3, 4, 5],
    "Brand": ["Toyota", "Mazda", "NISSAN", "Ford", "BYD"],
    "Quty": [20, 15, 7, 10, 25],
}

DEFAULT_DATA2 = {
    "ID": [1, 2, 3, 4, 5],
    "Brand": ["Toyota", "Mazda", "NISSAN", "Ford", "BYD"],
    "Exported": [0, 0, 0, 0, 0],
    "Price": [12000, 40000, 100000, 55000, 25000],
}


def load_dfs() -> tuple[pd.DataFrame, pd.DataFrame]:
    if INVENTORY_FILE.exists() and EXPORTS_FILE.exists():
        df1 = pd.read_csv(INVENTORY_FILE)
        df2 = pd.read_csv(EXPORTS_FILE)
    else:
        df1 = pd.DataFrame(DEFAULT_DATA1)
        df2 = pd.DataFrame(DEFAULT_DATA2)
        save_dfs(df1, df2)

    df1["ID"] = df1["ID"].astype(int)
    df1["Brand"] = df1["Brand"].astype(str)
    df1["Quty"] = df1["Quty"].astype(int)

    df2["ID"] = df2["ID"].astype(int)
    df2["Brand"] = df2["Brand"].astype(str)
    df2["Exported"] = df2["Exported"].astype(int)
    df2["Price"] = df2["Price"].astype(int)
    return df1, df2


def save_dfs(df1: pd.DataFrame, df2: pd.DataFrame) -> None:
    df1.to_csv(INVENTORY_FILE, index=False)
    df2.to_csv(EXPORTS_FILE, index=False)


class CarCreate(BaseModel):
    id: int = Field(..., gt=0)
    brand: str = Field(..., min_length=1)
    quty: int = Field(..., ge=0)
    price: int = Field(..., ge=0)


class CarUpdate(BaseModel):
    brand: str = Field(..., min_length=1)
    quty: int = Field(..., ge=0)


class ExportAdd(BaseModel):
    car_id: int
    add_qty: int = Field(..., gt=0)


app = FastAPI(title="Car Inventory & Export API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/cars")
def get_cars():
    df1, df2 = load_dfs()
    merged = pd.merge(
        df1,
        df2[["ID", "Exported", "Price"]],
        on="ID",
        how="left",
    ).fillna({"Exported": 0, "Price": 0})
    merged["Exported"] = merged["Exported"].astype(int)
    merged["Price"] = merged["Price"].astype(int)
    merged["Remain"] = merged["Quty"] - merged["Exported"]
    merged["Total_Price"] = merged["Exported"] * merged["Price"]
    return merged.to_dict(orient="records")


@app.post("/api/cars", status_code=201)
def add_car(payload: CarCreate):
    df1, df2 = load_dfs()
    if payload.id in df1["ID"].values:
        raise HTTPException(status_code=400, detail="ID already exists.")

    new_row1 = pd.DataFrame([{
        "ID": payload.id,
        "Brand": payload.brand.strip(),
        "Quty": payload.quty,
    }])
    new_row2 = pd.DataFrame([{
        "ID": payload.id,
        "Brand": payload.brand.strip(),
        "Exported": 0,
        "Price": payload.price,
    }])

    df1 = pd.concat([df1, new_row1], ignore_index=True)
    df2 = pd.concat([df2, new_row2], ignore_index=True)
    save_dfs(df1, df2)
    return {"message": "Car added successfully."}


@app.put("/api/cars/{car_id}")
def update_car(car_id: int, payload: CarUpdate):
    df1, df2 = load_dfs()
    mask1 = df1["ID"] == car_id
    if not mask1.any():
        raise HTTPException(status_code=404, detail="Car ID not found.")

    df1.loc[mask1, "Brand"] = payload.brand.strip()
    df1.loc[mask1, "Quty"] = payload.quty

    mask2 = df2["ID"] == car_id
    if mask2.any():
        df2.loc[mask2, "Brand"] = payload.brand.strip()

    save_dfs(df1, df2)
    return {"message": "Car updated successfully."}


@app.delete("/api/cars/{car_id}")
def delete_car(car_id: int):
    df1, df2 = load_dfs()
    if not (df1["ID"] == car_id).any():
        raise HTTPException(status_code=404, detail="Car ID not found.")

    df1 = df1[df1["ID"] != car_id].reset_index(drop=True)
    df2 = df2[df2["ID"] != car_id].reset_index(drop=True)
    save_dfs(df1, df2)
    return {"message": "Car deleted successfully."}


@app.post("/api/exports")
def add_export(payload: ExportAdd):
    df1, df2 = load_dfs()
    mask1 = df1["ID"] == payload.car_id
    mask2 = df2["ID"] == payload.car_id

    if not mask2.any():
        raise HTTPException(status_code=404, detail="Car ID not found.")

    quty = int(df1.loc[mask1, "Quty"].iloc[0]) if mask1.any() else payload.add_qty
    exported = int(df2.loc[mask2, "Exported"].iloc[0])
    available = quty - exported

    if payload.add_qty > available:
        raise HTTPException(
            status_code=400,
            detail=f"Not enough stock! Remaining available: {available}",
        )

    df2.loc[mask2, "Exported"] = exported + payload.add_qty
    save_dfs(df1, df2)
    return {"message": "Export added successfully."}


@app.get("/api/chart/total-price")
def get_total_price_chart():
    _, df2 = load_dfs()
    df2["Total Price"] = df2["Exported"] * df2["Price"]
    summary = df2.groupby("Brand", as_index=False)["Total Price"].sum()

    sns.set_theme(style="whitegrid")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sns.barplot(
        data=summary,
        x="Brand",
        y="Total Price",
        hue="Brand",
        palette="Blues_d",
        legend=False,
        ax=ax,
    )
    ax.set_title("Total Export Price by Brand")
    ax.set_xlabel("Brand")
    ax.set_ylabel("Total Price ($)")
    plt.tight_layout()
    plt.savefig(CHART_FILE, dpi=200, bbox_inches="tight")
    plt.close(fig)

    return FileResponse(CHART_FILE, media_type="image/png")