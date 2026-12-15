"""信用评分 —— HTTP 接口层。

路由前缀 ``/eldercare/credit``，权限标识 ``module_eldercare:credit:*``。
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
    CreditCreateSchema,
    CreditOutSchema,
    CreditQueryParam,
    CreditUpdateSchema,
)
from .service import CreditService

CreditRouter = APIRouter(route_class=OperationLogRoute, prefix="/credit", tags=["居家养老-信用评分"])


@CreditRouter.get("/detail/{id}", summary="获取信用评分详情", response_model=ResponseSchema[CreditOutSchema])
async def get_credit_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:credit:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: CreditOutSchema = await CreditService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取信用评分详情成功")


@CreditRouter.get("/list", summary="分页查询信用评分", response_model=ResponseSchema[PageResultSchema[CreditOutSchema]])
async def get_credit_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:credit:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[CreditQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[CreditOutSchema] = await CreditService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询信用评分列表成功")


@CreditRouter.get("/all", summary="查询信用评分全量列表", response_model=ResponseSchema[list[CreditOutSchema]])
async def get_credit_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:credit:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[CreditQueryParam, Query()],
) -> JSONResponse:
    result_list: list[CreditOutSchema] = await CreditService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询信用评分列表成功")


@CreditRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建信用评分",
    response_model=ResponseSchema[CreditOutSchema],
)
async def create_credit_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:credit:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[CreditCreateSchema, Body(description="信用评分创建参数")],
) -> JSONResponse:
    result_dict: CreditOutSchema = await CreditService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建信用评分成功")


@CreditRouter.put("/update/{id}", summary="修改信用评分", response_model=ResponseSchema[CreditOutSchema])
async def update_credit_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:credit:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[CreditUpdateSchema, Body(description="信用评分修改参数")],
) -> JSONResponse:
    result_dict: CreditOutSchema = await CreditService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改信用评分成功")


@CreditRouter.delete("/delete", summary="删除信用评分", response_model=ResponseSchema[None])
async def delete_credit_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:credit:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await CreditService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除信用评分成功")


@CreditRouter.patch("/restore", summary="恢复信用评分", response_model=ResponseSchema[None])
async def restore_credit_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:credit:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await CreditService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复信用评分成功")
