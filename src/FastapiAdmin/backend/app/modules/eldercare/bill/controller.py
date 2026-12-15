"""账单 —— HTTP 接口层。

路由前缀 ``/eldercare/bill``，权限标识 ``module_eldercare:bill:*``。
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
    BillCreateSchema,
    BillOutSchema,
    BillQueryParam,
    BillUpdateSchema,
)
from .service import BillService

BillRouter = APIRouter(route_class=OperationLogRoute, prefix="/bill", tags=["居家养老-账单"])


@BillRouter.get("/detail/{id}", summary="获取账单详情", response_model=ResponseSchema[BillOutSchema])
async def get_bill_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:bill:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: BillOutSchema = await BillService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取账单详情成功")


@BillRouter.get(
    "/detail-by-code/{bill_id}",
    summary="按业务码获取账单详情",
    response_model=ResponseSchema[BillOutSchema],
)
async def get_bill_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:bill:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    bill_id: Annotated[str, Path(description="账单业务码", max_length=32)],
) -> JSONResponse:
    result_dict: BillOutSchema = await BillService(auth, db).detail_by_code(code=bill_id)
    return SuccessResponse(data=result_dict, msg="获取账单详情成功")


@BillRouter.get("/list", summary="分页查询账单", response_model=ResponseSchema[PageResultSchema[BillOutSchema]])
async def get_bill_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:bill:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[BillQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[BillOutSchema] = await BillService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询账单列表成功")


@BillRouter.get("/all", summary="查询账单全量列表", response_model=ResponseSchema[list[BillOutSchema]])
async def get_bill_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:bill:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[BillQueryParam, Query()],
) -> JSONResponse:
    result_list: list[BillOutSchema] = await BillService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询账单列表成功")


@BillRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建账单",
    response_model=ResponseSchema[BillOutSchema],
)
async def create_bill_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:bill:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[BillCreateSchema, Body(description="账单创建参数")],
) -> JSONResponse:
    result_dict: BillOutSchema = await BillService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建账单成功")


@BillRouter.put("/update/{id}", summary="修改账单", response_model=ResponseSchema[BillOutSchema])
async def update_bill_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:bill:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[BillUpdateSchema, Body(description="账单修改参数")],
) -> JSONResponse:
    result_dict: BillOutSchema = await BillService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改账单成功")


@BillRouter.delete("/delete", summary="删除账单", response_model=ResponseSchema[None])
async def delete_bill_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:bill:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await BillService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除账单成功")


@BillRouter.patch("/restore", summary="恢复账单", response_model=ResponseSchema[None])
async def restore_bill_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:bill:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await BillService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复账单成功")
