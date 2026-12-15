"""投诉工单 —— HTTP 接口层。

路由前缀 ``/eldercare/complaint``，权限标识 ``module_eldercare:complaint:*``。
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
    ComplaintCreateSchema,
    ComplaintOutSchema,
    ComplaintQueryParam,
    ComplaintUpdateSchema,
)
from .service import ComplaintService

ComplaintRouter = APIRouter(route_class=OperationLogRoute, prefix="/complaint", tags=["居家养老-投诉工单"])


@ComplaintRouter.get("/detail/{id}", summary="获取投诉工单详情", response_model=ResponseSchema[ComplaintOutSchema])
async def get_complaint_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:complaint:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: ComplaintOutSchema = await ComplaintService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取投诉工单详情成功")


@ComplaintRouter.get(
    "/detail-by-code/{complaint_id}",
    summary="按业务码获取投诉工单详情",
    response_model=ResponseSchema[ComplaintOutSchema],
)
async def get_complaint_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:complaint:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    complaint_id: Annotated[str, Path(description="投诉工单业务码", max_length=32)],
) -> JSONResponse:
    result_dict: ComplaintOutSchema = await ComplaintService(auth, db).detail_by_code(code=complaint_id)
    return SuccessResponse(data=result_dict, msg="获取投诉工单详情成功")


@ComplaintRouter.get("/list", summary="分页查询投诉工单", response_model=ResponseSchema[PageResultSchema[ComplaintOutSchema]])
async def get_complaint_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:complaint:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[ComplaintQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[ComplaintOutSchema] = await ComplaintService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询投诉工单列表成功")


@ComplaintRouter.get("/all", summary="查询投诉工单全量列表", response_model=ResponseSchema[list[ComplaintOutSchema]])
async def get_complaint_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:complaint:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[ComplaintQueryParam, Query()],
) -> JSONResponse:
    result_list: list[ComplaintOutSchema] = await ComplaintService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询投诉工单列表成功")


@ComplaintRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建投诉工单",
    response_model=ResponseSchema[ComplaintOutSchema],
)
async def create_complaint_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:complaint:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[ComplaintCreateSchema, Body(description="投诉工单创建参数")],
) -> JSONResponse:
    result_dict: ComplaintOutSchema = await ComplaintService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建投诉工单成功")


@ComplaintRouter.put("/update/{id}", summary="修改投诉工单", response_model=ResponseSchema[ComplaintOutSchema])
async def update_complaint_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:complaint:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[ComplaintUpdateSchema, Body(description="投诉工单修改参数")],
) -> JSONResponse:
    result_dict: ComplaintOutSchema = await ComplaintService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改投诉工单成功")


@ComplaintRouter.delete("/delete", summary="删除投诉工单", response_model=ResponseSchema[None])
async def delete_complaint_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:complaint:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await ComplaintService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除投诉工单成功")


@ComplaintRouter.patch("/restore", summary="恢复投诉工单", response_model=ResponseSchema[None])
async def restore_complaint_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:complaint:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await ComplaintService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复投诉工单成功")
