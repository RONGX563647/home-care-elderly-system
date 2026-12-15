"""补贴台账 —— HTTP 接口层。

路由前缀 ``/eldercare/subsidy``，权限标识 ``module_eldercare:subsidy:*``。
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
    SubsidyCreateSchema,
    SubsidyOutSchema,
    SubsidyQueryParam,
    SubsidyUpdateSchema,
)
from .service import SubsidyService

SubsidyRouter = APIRouter(route_class=OperationLogRoute, prefix="/subsidy", tags=["居家养老-补贴台账"])


@SubsidyRouter.get("/detail/{id}", summary="获取补贴台账详情", response_model=ResponseSchema[SubsidyOutSchema])
async def get_subsidy_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:subsidy:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: SubsidyOutSchema = await SubsidyService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取补贴台账详情成功")


@SubsidyRouter.get("/list", summary="分页查询补贴台账", response_model=ResponseSchema[PageResultSchema[SubsidyOutSchema]])
async def get_subsidy_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:subsidy:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[SubsidyQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[SubsidyOutSchema] = await SubsidyService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询补贴台账列表成功")


@SubsidyRouter.get("/all", summary="查询补贴台账全量列表", response_model=ResponseSchema[list[SubsidyOutSchema]])
async def get_subsidy_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:subsidy:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[SubsidyQueryParam, Query()],
) -> JSONResponse:
    result_list: list[SubsidyOutSchema] = await SubsidyService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询补贴台账列表成功")


@SubsidyRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建补贴台账",
    response_model=ResponseSchema[SubsidyOutSchema],
)
async def create_subsidy_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:subsidy:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[SubsidyCreateSchema, Body(description="补贴台账创建参数")],
) -> JSONResponse:
    result_dict: SubsidyOutSchema = await SubsidyService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建补贴台账成功")


@SubsidyRouter.put("/update/{id}", summary="修改补贴台账", response_model=ResponseSchema[SubsidyOutSchema])
async def update_subsidy_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:subsidy:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[SubsidyUpdateSchema, Body(description="补贴台账修改参数")],
) -> JSONResponse:
    result_dict: SubsidyOutSchema = await SubsidyService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改补贴台账成功")


@SubsidyRouter.delete("/delete", summary="删除补贴台账", response_model=ResponseSchema[None])
async def delete_subsidy_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:subsidy:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await SubsidyService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除补贴台账成功")


@SubsidyRouter.patch("/restore", summary="恢复补贴台账", response_model=ResponseSchema[None])
async def restore_subsidy_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:subsidy:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await SubsidyService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复补贴台账成功")
