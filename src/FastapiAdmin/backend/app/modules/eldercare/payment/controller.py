"""支付流水 —— HTTP 接口层。

路由前缀 ``/eldercare/payment``，权限标识 ``module_eldercare:payment:*``。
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
    PaymentCreateSchema,
    PaymentOutSchema,
    PaymentQueryParam,
    PaymentUpdateSchema,
)
from .service import PaymentService

PaymentRouter = APIRouter(route_class=OperationLogRoute, prefix="/payment", tags=["居家养老-支付流水"])


@PaymentRouter.get("/detail/{id}", summary="获取支付流水详情", response_model=ResponseSchema[PaymentOutSchema])
async def get_payment_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:payment:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: PaymentOutSchema = await PaymentService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取支付流水详情成功")


@PaymentRouter.get("/list", summary="分页查询支付流水", response_model=ResponseSchema[PageResultSchema[PaymentOutSchema]])
async def get_payment_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:payment:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[PaymentQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[PaymentOutSchema] = await PaymentService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询支付流水列表成功")


@PaymentRouter.get("/all", summary="查询支付流水全量列表", response_model=ResponseSchema[list[PaymentOutSchema]])
async def get_payment_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:payment:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[PaymentQueryParam, Query()],
) -> JSONResponse:
    result_list: list[PaymentOutSchema] = await PaymentService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询支付流水列表成功")


@PaymentRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建支付流水",
    response_model=ResponseSchema[PaymentOutSchema],
)
async def create_payment_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:payment:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[PaymentCreateSchema, Body(description="支付流水创建参数")],
) -> JSONResponse:
    result_dict: PaymentOutSchema = await PaymentService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建支付流水成功")


@PaymentRouter.put("/update/{id}", summary="修改支付流水", response_model=ResponseSchema[PaymentOutSchema])
async def update_payment_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:payment:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[PaymentUpdateSchema, Body(description="支付流水修改参数")],
) -> JSONResponse:
    result_dict: PaymentOutSchema = await PaymentService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改支付流水成功")


@PaymentRouter.delete("/delete", summary="删除支付流水", response_model=ResponseSchema[None])
async def delete_payment_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:payment:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await PaymentService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除支付流水成功")


@PaymentRouter.patch("/restore", summary="恢复支付流水", response_model=ResponseSchema[None])
async def restore_payment_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:payment:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await PaymentService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复支付流水成功")
