"""计费规则 —— HTTP 接口层。

路由前缀 ``/eldercare/price-rule``，权限标识 ``module_eldercare:price_rule:*``。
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
    PriceRuleCreateSchema,
    PriceRuleOutSchema,
    PriceRuleQueryParam,
    PriceRuleUpdateSchema,
)
from .service import PriceRuleService

PriceRuleRouter = APIRouter(route_class=OperationLogRoute, prefix="/price-rule", tags=["居家养老-计费规则"])


@PriceRuleRouter.get("/detail/{id}", summary="获取计费规则详情", response_model=ResponseSchema[PriceRuleOutSchema])
async def get_price_rule_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:price_rule:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: PriceRuleOutSchema = await PriceRuleService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取计费规则详情成功")


@PriceRuleRouter.get("/list", summary="分页查询计费规则", response_model=ResponseSchema[PageResultSchema[PriceRuleOutSchema]])
async def get_price_rule_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:price_rule:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[PriceRuleQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[PriceRuleOutSchema] = await PriceRuleService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询计费规则列表成功")


@PriceRuleRouter.get("/all", summary="查询计费规则全量列表", response_model=ResponseSchema[list[PriceRuleOutSchema]])
async def get_price_rule_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:price_rule:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[PriceRuleQueryParam, Query()],
) -> JSONResponse:
    result_list: list[PriceRuleOutSchema] = await PriceRuleService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询计费规则列表成功")


@PriceRuleRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建计费规则",
    response_model=ResponseSchema[PriceRuleOutSchema],
)
async def create_price_rule_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:price_rule:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[PriceRuleCreateSchema, Body(description="计费规则创建参数")],
) -> JSONResponse:
    result_dict: PriceRuleOutSchema = await PriceRuleService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建计费规则成功")


@PriceRuleRouter.put("/update/{id}", summary="修改计费规则", response_model=ResponseSchema[PriceRuleOutSchema])
async def update_price_rule_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:price_rule:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[PriceRuleUpdateSchema, Body(description="计费规则修改参数")],
) -> JSONResponse:
    result_dict: PriceRuleOutSchema = await PriceRuleService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改计费规则成功")


@PriceRuleRouter.delete("/delete", summary="删除计费规则", response_model=ResponseSchema[None])
async def delete_price_rule_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:price_rule:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await PriceRuleService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除计费规则成功")


@PriceRuleRouter.patch("/restore", summary="恢复计费规则", response_model=ResponseSchema[None])
async def restore_price_rule_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:price_rule:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await PriceRuleService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复计费规则成功")
