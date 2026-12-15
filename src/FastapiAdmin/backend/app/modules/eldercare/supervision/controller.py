"""监管检查 —— HTTP 接口层。

路由前缀 ``/eldercare/supervision``，权限标识 ``module_eldercare:supervision:*``。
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
    SupervisionCreateSchema,
    SupervisionOutSchema,
    SupervisionQueryParam,
    SupervisionUpdateSchema,
)
from .service import SupervisionService

SupervisionRouter = APIRouter(route_class=OperationLogRoute, prefix="/supervision", tags=["居家养老-监管检查"])


@SupervisionRouter.get("/detail/{id}", summary="获取监管检查详情", response_model=ResponseSchema[SupervisionOutSchema])
async def get_supervision_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:supervision:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: SupervisionOutSchema = await SupervisionService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取监管检查详情成功")


@SupervisionRouter.get("/list", summary="分页查询监管检查", response_model=ResponseSchema[PageResultSchema[SupervisionOutSchema]])
async def get_supervision_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:supervision:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[SupervisionQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[SupervisionOutSchema] = await SupervisionService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询监管检查列表成功")


@SupervisionRouter.get("/all", summary="查询监管检查全量列表", response_model=ResponseSchema[list[SupervisionOutSchema]])
async def get_supervision_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:supervision:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[SupervisionQueryParam, Query()],
) -> JSONResponse:
    result_list: list[SupervisionOutSchema] = await SupervisionService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询监管检查列表成功")


@SupervisionRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建监管检查",
    response_model=ResponseSchema[SupervisionOutSchema],
)
async def create_supervision_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:supervision:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[SupervisionCreateSchema, Body(description="监管检查创建参数")],
) -> JSONResponse:
    result_dict: SupervisionOutSchema = await SupervisionService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建监管检查成功")


@SupervisionRouter.put("/update/{id}", summary="修改监管检查", response_model=ResponseSchema[SupervisionOutSchema])
async def update_supervision_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:supervision:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[SupervisionUpdateSchema, Body(description="监管检查修改参数")],
) -> JSONResponse:
    result_dict: SupervisionOutSchema = await SupervisionService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改监管检查成功")


@SupervisionRouter.delete("/delete", summary="删除监管检查", response_model=ResponseSchema[None])
async def delete_supervision_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:supervision:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await SupervisionService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除监管检查成功")


@SupervisionRouter.patch("/restore", summary="恢复监管检查", response_model=ResponseSchema[None])
async def restore_supervision_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:supervision:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await SupervisionService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复监管检查成功")
