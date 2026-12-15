"""服务人员 —— HTTP 接口层。

路由前缀 ``/eldercare/caregiver``，权限标识 ``module_eldercare:caregiver:*``。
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
    CaregiverCreateSchema,
    CaregiverOutSchema,
    CaregiverQueryParam,
    CaregiverUpdateSchema,
)
from .service import CaregiverService

CaregiverRouter = APIRouter(route_class=OperationLogRoute, prefix="/caregiver", tags=["居家养老-服务人员"])


@CaregiverRouter.get("/detail/{id}", summary="获取服务人员详情", response_model=ResponseSchema[CaregiverOutSchema])
async def get_caregiver_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:caregiver:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: CaregiverOutSchema = await CaregiverService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取服务人员详情成功")


@CaregiverRouter.get(
    "/detail-by-code/{caregiver_id}",
    summary="按业务码获取服务人员详情",
    response_model=ResponseSchema[CaregiverOutSchema],
)
async def get_caregiver_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:caregiver:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    caregiver_id: Annotated[str, Path(description="服务人员业务码", max_length=32)],
) -> JSONResponse:
    result_dict: CaregiverOutSchema = await CaregiverService(auth, db).detail_by_code(code=caregiver_id)
    return SuccessResponse(data=result_dict, msg="获取服务人员详情成功")


@CaregiverRouter.get("/list", summary="分页查询服务人员", response_model=ResponseSchema[PageResultSchema[CaregiverOutSchema]])
async def get_caregiver_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:caregiver:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[CaregiverQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[CaregiverOutSchema] = await CaregiverService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询服务人员列表成功")


@CaregiverRouter.get("/all", summary="查询服务人员全量列表", response_model=ResponseSchema[list[CaregiverOutSchema]])
async def get_caregiver_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:caregiver:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[CaregiverQueryParam, Query()],
) -> JSONResponse:
    result_list: list[CaregiverOutSchema] = await CaregiverService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询服务人员列表成功")


@CaregiverRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建服务人员",
    response_model=ResponseSchema[CaregiverOutSchema],
)
async def create_caregiver_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:caregiver:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[CaregiverCreateSchema, Body(description="服务人员创建参数")],
) -> JSONResponse:
    result_dict: CaregiverOutSchema = await CaregiverService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建服务人员成功")


@CaregiverRouter.put("/update/{id}", summary="修改服务人员", response_model=ResponseSchema[CaregiverOutSchema])
async def update_caregiver_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:caregiver:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[CaregiverUpdateSchema, Body(description="服务人员修改参数")],
) -> JSONResponse:
    result_dict: CaregiverOutSchema = await CaregiverService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改服务人员成功")


@CaregiverRouter.delete("/delete", summary="删除服务人员", response_model=ResponseSchema[None])
async def delete_caregiver_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:caregiver:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await CaregiverService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除服务人员成功")


@CaregiverRouter.patch("/restore", summary="恢复服务人员", response_model=ResponseSchema[None])
async def restore_caregiver_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:caregiver:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await CaregiverService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复服务人员成功")
