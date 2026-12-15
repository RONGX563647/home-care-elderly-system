"""回访记录 —— HTTP 接口层。

路由前缀 ``/eldercare/visit``，权限标识 ``module_eldercare:visit:*``。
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
    VisitCreateSchema,
    VisitOutSchema,
    VisitQueryParam,
    VisitUpdateSchema,
)
from .service import VisitService

VisitRouter = APIRouter(route_class=OperationLogRoute, prefix="/visit", tags=["居家养老-回访记录"])


@VisitRouter.get("/detail/{id}", summary="获取回访记录详情", response_model=ResponseSchema[VisitOutSchema])
async def get_visit_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:visit:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: VisitOutSchema = await VisitService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取回访记录详情成功")


@VisitRouter.get("/list", summary="分页查询回访记录", response_model=ResponseSchema[PageResultSchema[VisitOutSchema]])
async def get_visit_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:visit:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[VisitQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[VisitOutSchema] = await VisitService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询回访记录列表成功")


@VisitRouter.get("/all", summary="查询回访记录全量列表", response_model=ResponseSchema[list[VisitOutSchema]])
async def get_visit_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:visit:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[VisitQueryParam, Query()],
) -> JSONResponse:
    result_list: list[VisitOutSchema] = await VisitService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询回访记录列表成功")


@VisitRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建回访记录",
    response_model=ResponseSchema[VisitOutSchema],
)
async def create_visit_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:visit:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[VisitCreateSchema, Body(description="回访记录创建参数")],
) -> JSONResponse:
    result_dict: VisitOutSchema = await VisitService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建回访记录成功")


@VisitRouter.put("/update/{id}", summary="修改回访记录", response_model=ResponseSchema[VisitOutSchema])
async def update_visit_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:visit:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[VisitUpdateSchema, Body(description="回访记录修改参数")],
) -> JSONResponse:
    result_dict: VisitOutSchema = await VisitService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改回访记录成功")


@VisitRouter.delete("/delete", summary="删除回访记录", response_model=ResponseSchema[None])
async def delete_visit_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:visit:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await VisitService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除回访记录成功")


@VisitRouter.patch("/restore", summary="恢复回访记录", response_model=ResponseSchema[None])
async def restore_visit_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:visit:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await VisitService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复回访记录成功")
