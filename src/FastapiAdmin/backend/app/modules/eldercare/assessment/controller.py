"""能力评估 —— HTTP 接口层。

路由前缀 ``/eldercare/assessment``，权限标识 ``module_eldercare:assessment:*``。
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
    AssessmentCreateSchema,
    AssessmentOutSchema,
    AssessmentQueryParam,
    AssessmentUpdateSchema,
)
from .service import AssessmentService

AssessmentRouter = APIRouter(route_class=OperationLogRoute, prefix="/assessment", tags=["居家养老-能力评估"])


@AssessmentRouter.get("/detail/{id}", summary="获取能力评估详情", response_model=ResponseSchema[AssessmentOutSchema])
async def get_assessment_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:assessment:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: AssessmentOutSchema = await AssessmentService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取能力评估详情成功")


@AssessmentRouter.get(
    "/detail-by-code/{assess_id}",
    summary="按业务码获取能力评估详情",
    response_model=ResponseSchema[AssessmentOutSchema],
)
async def get_assessment_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:assessment:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    assess_id: Annotated[str, Path(description="能力评估业务码", max_length=32)],
) -> JSONResponse:
    result_dict: AssessmentOutSchema = await AssessmentService(auth, db).detail_by_code(code=assess_id)
    return SuccessResponse(data=result_dict, msg="获取能力评估详情成功")


@AssessmentRouter.get("/list", summary="分页查询能力评估", response_model=ResponseSchema[PageResultSchema[AssessmentOutSchema]])
async def get_assessment_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:assessment:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[AssessmentQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[AssessmentOutSchema] = await AssessmentService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询能力评估列表成功")


@AssessmentRouter.get("/all", summary="查询能力评估全量列表", response_model=ResponseSchema[list[AssessmentOutSchema]])
async def get_assessment_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:assessment:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[AssessmentQueryParam, Query()],
) -> JSONResponse:
    result_list: list[AssessmentOutSchema] = await AssessmentService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询能力评估列表成功")


@AssessmentRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建能力评估",
    response_model=ResponseSchema[AssessmentOutSchema],
)
async def create_assessment_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:assessment:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[AssessmentCreateSchema, Body(description="能力评估创建参数")],
) -> JSONResponse:
    result_dict: AssessmentOutSchema = await AssessmentService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建能力评估成功")


@AssessmentRouter.put("/update/{id}", summary="修改能力评估", response_model=ResponseSchema[AssessmentOutSchema])
async def update_assessment_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:assessment:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[AssessmentUpdateSchema, Body(description="能力评估修改参数")],
) -> JSONResponse:
    result_dict: AssessmentOutSchema = await AssessmentService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改能力评估成功")


@AssessmentRouter.delete("/delete", summary="删除能力评估", response_model=ResponseSchema[None])
async def delete_assessment_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:assessment:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await AssessmentService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除能力评估成功")


@AssessmentRouter.patch("/restore", summary="恢复能力评估", response_model=ResponseSchema[None])
async def restore_assessment_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:assessment:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await AssessmentService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复能力评估成功")
