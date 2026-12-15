"""预警记录 —— HTTP 接口层。

路由前缀 ``/eldercare/alert``，权限标识 ``module_eldercare:alert:*``。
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
    AlertCreateSchema,
    AlertOutSchema,
    AlertQueryParam,
    AlertUpdateSchema,
)
from .service import AlertService

AlertRouter = APIRouter(route_class=OperationLogRoute, prefix="/alert", tags=["居家养老-预警记录"])


@AlertRouter.get("/detail/{id}", summary="获取预警记录详情", response_model=ResponseSchema[AlertOutSchema])
async def get_alert_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:alert:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: AlertOutSchema = await AlertService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取预警记录详情成功")


@AlertRouter.get(
    "/detail-by-code/{alert_id}",
    summary="按业务码获取预警记录详情",
    response_model=ResponseSchema[AlertOutSchema],
)
async def get_alert_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:alert:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    alert_id: Annotated[str, Path(description="预警记录业务码", max_length=32)],
) -> JSONResponse:
    result_dict: AlertOutSchema = await AlertService(auth, db).detail_by_code(code=alert_id)
    return SuccessResponse(data=result_dict, msg="获取预警记录详情成功")


@AlertRouter.get("/list", summary="分页查询预警记录", response_model=ResponseSchema[PageResultSchema[AlertOutSchema]])
async def get_alert_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:alert:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[AlertQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[AlertOutSchema] = await AlertService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询预警记录列表成功")


@AlertRouter.get("/all", summary="查询预警记录全量列表", response_model=ResponseSchema[list[AlertOutSchema]])
async def get_alert_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:alert:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[AlertQueryParam, Query()],
) -> JSONResponse:
    result_list: list[AlertOutSchema] = await AlertService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询预警记录列表成功")


@AlertRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建预警记录",
    response_model=ResponseSchema[AlertOutSchema],
)
async def create_alert_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:alert:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[AlertCreateSchema, Body(description="预警记录创建参数")],
) -> JSONResponse:
    result_dict: AlertOutSchema = await AlertService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建预警记录成功")


@AlertRouter.put("/update/{id}", summary="修改预警记录", response_model=ResponseSchema[AlertOutSchema])
async def update_alert_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:alert:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[AlertUpdateSchema, Body(description="预警记录修改参数")],
) -> JSONResponse:
    result_dict: AlertOutSchema = await AlertService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改预警记录成功")


@AlertRouter.delete("/delete", summary="删除预警记录", response_model=ResponseSchema[None])
async def delete_alert_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:alert:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await AlertService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除预警记录成功")


@AlertRouter.patch("/restore", summary="恢复预警记录", response_model=ResponseSchema[None])
async def restore_alert_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:alert:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await AlertService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复预警记录成功")
