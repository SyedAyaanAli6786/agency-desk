from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import timedelta
import uuid

from app import auth, schemas, models
from app.database import get_db

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/token", response_model=schemas.Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.User).filter(models.User.email == form_data.username))
    user = result.scalars().first()
    
    if not user or not auth.verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": str(user.id)}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=schemas.UserOut)
async def read_users_me(current_user: models.User = Depends(auth.get_current_user)):
    return current_user

@router.get("/tenants")
async def get_my_tenants(current_user: models.User = Depends(auth.get_current_user), db: AsyncSession = Depends(get_db)):
    # Returns all tenants this user belongs to
    result = await db.execute(
        select(models.TenantUser, models.Tenant)
        .join(models.Tenant, models.TenantUser.tenant_id == models.Tenant.id)
        .filter(models.TenantUser.user_id == current_user.id)
    )
    tenants = []
    for tu, tenant in result:
        tenants.append({
            "id": tenant.id,
            "name": tenant.name,
            "role": tu.role,
            "client_id": tu.client_id
        })
    return tenants
