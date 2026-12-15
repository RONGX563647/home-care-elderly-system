"""服务项目 —— HTTP 接口层。

路由前缀 ``/eldercare/service-item``，权限标识 ``module_eldercare:service_item:*``。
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
    ServiceItemCreateSchema,
    ServiceItemOutSchema,
    ServiceItemQueryParam,
    ServiceItemUpdateSchema,
)
from .service import ServiceItemService

ServiceItemRouter = APIRouter(route_class=OperationLogRoute, prefix="/service-item", tags=["居家养老-服务项目"])


@ServiceItemRouter.get("/detail/{id}", summary="获取服务项目详情", response_model=ResponseSchema[ServiceItemOutSchema])
async def get_service_item_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:service_item:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: ServiceItemOutSchema = await ServiceItemService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取服务项目详情成功")


@ServiceItemRouter.get(
    "/detail-by-code/{item_id}",
    summary="按业务码获取服务项目详情",
    response_model=ResponseSchema[ServiceItemOutSchema],
)
async def get_service_item_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:service_item:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    item_id: Annotated[str, Path(description="服务项目业务码", max_length=32)],
) -> JSONResponse:
    result_dict: ServiceItemOutSchema = await ServiceItemService(auth, db).detail_by_code(code=item_id)
    return SuccessResponse(data=result_dict, msg="获取服务项目详情成功")


@ServiceItemRouter.get("/list", summary="分页查询服务项目", response_model=ResponseSchema[PageResultSchema[ServiceItemOutSchema]])
async def get_service_item_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:service_item:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[ServiceItemQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[ServiceItemOutSchema] = await ServiceItemService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询服务项目列表成功")


@ServiceItemRouter.get("/all", summary="查询服务项目全量列表", response_model=ResponseSchema[list[ServiceItemOutSchema]])
async def get_service_item_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:service_item:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[ServiceItemQueryParam, Query()],
) -> JSONResponse:
    result_list: list[ServiceItemOutSchema] = await ServiceItemService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询服务项目列表成功")


@ServiceItemRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建服务项目",
    response_model=ResponseSchema[ServiceItemOutSchema],
)
async def create_service_item_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:service_item:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[ServiceItemCreateSchema, Body(description="服务项目创建参数")],
) -> JSONResponse:
    result_dict: ServiceItemOutSchema = await ServiceItemService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建服务项目成功")


@ServiceItemRouter.put("/update/{id}", summary="修改服务项目", response_model=ResponseSchema[ServiceItemOutSchema])
async def update_service_item_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:service_item:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[ServiceItemUpdateSchema, Body(description="服务项目修改参数")],
) -> JSONResponse:
    result_dict: ServiceItemOutSchema = await ServiceItemService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改服务项目成功")


@ServiceItemRouter.delete("/delete", summary="删除服务项目", response_model=ResponseSchema[None])
async def delete_service_item_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:service_item:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await ServiceItemService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除服务项目成功")


@ServiceItemRouter.patch("/restore", summary="恢复服务项目", response_model=ResponseSchema[None])
async def restore_service_item_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:service_item:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await ServiceItemService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复服务项目成功")
