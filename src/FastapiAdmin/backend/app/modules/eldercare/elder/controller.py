"""老人档案 —— HTTP 接口层。

路由前缀 ``/eldercare/elder``，权限标识 ``module_eldercare:elder:*``。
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
    ElderCreateSchema,
    ElderOutSchema,
    ElderQueryParam,
    ElderUpdateSchema,
)
from .service import ElderService

ElderRouter = APIRouter(route_class=OperationLogRoute, prefix="/elder", tags=["居家养老-老人档案"])


@ElderRouter.get("/detail/{id}", summary="获取老人档案详情", response_model=ResponseSchema[ElderOutSchema])
async def get_elder_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:elder:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: ElderOutSchema = await ElderService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取老人档案详情成功")


@ElderRouter.get(
    "/detail-by-code/{elder_id}",
    summary="按业务码获取老人档案详情",
    response_model=ResponseSchema[ElderOutSchema],
)
async def get_elder_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:elder:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    elder_id: Annotated[str, Path(description="老人档案业务码", max_length=32)],
) -> JSONResponse:
    result_dict: ElderOutSchema = await ElderService(auth, db).detail_by_code(code=elder_id)
    return SuccessResponse(data=result_dict, msg="获取老人档案详情成功")


@ElderRouter.get("/list", summary="分页查询老人档案", response_model=ResponseSchema[PageResultSchema[ElderOutSchema]])
async def get_elder_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:elder:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[ElderQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[ElderOutSchema] = await ElderService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询老人档案列表成功")


@ElderRouter.get("/all", summary="查询老人档案全量列表", response_model=ResponseSchema[list[ElderOutSchema]])
async def get_elder_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:elder:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[ElderQueryParam, Query()],
) -> JSONResponse:
    result_list: list[ElderOutSchema] = await ElderService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询老人档案列表成功")


@ElderRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建老人档案",
    response_model=ResponseSchema[ElderOutSchema],
)
async def create_elder_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:elder:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[ElderCreateSchema, Body(description="老人档案创建参数")],
) -> JSONResponse:
    result_dict: ElderOutSchema = await ElderService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建老人档案成功")


@ElderRouter.put("/update/{id}", summary="修改老人档案", response_model=ResponseSchema[ElderOutSchema])
async def update_elder_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:elder:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[ElderUpdateSchema, Body(description="老人档案修改参数")],
) -> JSONResponse:
    result_dict: ElderOutSchema = await ElderService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改老人档案成功")


@ElderRouter.delete("/delete", summary="删除老人档案", response_model=ResponseSchema[None])
async def delete_elder_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:elder:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await ElderService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除老人档案成功")


@ElderRouter.patch("/restore", summary="恢复老人档案", response_model=ResponseSchema[None])
async def restore_elder_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:elder:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await ElderService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复老人档案成功")
