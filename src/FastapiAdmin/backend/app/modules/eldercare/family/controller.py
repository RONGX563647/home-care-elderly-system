"""家属联系人 —— HTTP 接口层。

路由前缀 ``/eldercare/family``，权限标识 ``module_eldercare:family:*``。
控制器只做「取参 → 调 Service → 包响应」，不写业务规则，也不接触 ORM 对象。
"""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query, Security, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_schema import AuthSchema, PageResultSchema, PaginationQueryParam
from app.core.dependencies import AuthPermission, db_getter
from app.core.router_class import OperationLogRoute

from .schema import (
    FamilyCreateSchema,
    FamilyOutSchema,
    FamilyQueryParam,
    FamilyUpdateSchema,
)
from .service import FamilyService

FamilyRouter = APIRouter(route_class=OperationLogRoute, prefix="/family", tags=["居家养老-家属联系人"])


@FamilyRouter.get("/detail/{id}", summary="获取家属联系人详情", response_model=ResponseSchema[FamilyOutSchema])
async def get_family_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:family:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: FamilyOutSchema = await FamilyService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取家属联系人详情成功")


@FamilyRouter.get("/list", summary="分页查询家属联系人", response_model=ResponseSchema[PageResultSchema[FamilyOutSchema]])
async def get_family_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:family:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[FamilyQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[FamilyOutSchema] = await FamilyService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询家属联系人列表成功")


@FamilyRouter.get("/all", summary="查询家属联系人全量列表", response_model=ResponseSchema[list[FamilyOutSchema]])
async def get_family_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:family:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[FamilyQueryParam, Query()],
) -> JSONResponse:
    result_list: list[FamilyOutSchema] = await FamilyService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询家属联系人列表成功")


@FamilyRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建家属联系人",
    response_model=ResponseSchema[FamilyOutSchema],
)
async def create_family_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:family:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[FamilyCreateSchema, Body(description="家属联系人创建参数")],
) -> JSONResponse:
    result_dict: FamilyOutSchema = await FamilyService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建家属联系人成功")


@FamilyRouter.put("/update/{id}", summary="修改家属联系人", response_model=ResponseSchema[FamilyOutSchema])
async def update_family_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:family:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[FamilyUpdateSchema, Body(description="家属联系人修改参数")],
) -> JSONResponse:
    result_dict: FamilyOutSchema = await FamilyService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改家属联系人成功")


@FamilyRouter.delete("/delete", summary="删除家属联系人", response_model=ResponseSchema[None])
async def delete_family_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:family:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await FamilyService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除家属联系人成功")


@FamilyRouter.patch("/restore", summary="恢复家属联系人", response_model=ResponseSchema[None])
async def restore_family_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:family:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await FamilyService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复家属联系人成功")
