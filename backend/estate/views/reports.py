from django.http import HttpResponse
from rest_framework.decorators import api_view, parser_classes
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from ..services import exports, importer, notifications
from ..services.reports import REPORTS, build
from .common import audit


@api_view(["GET"])
def report_list(request):
    lang = 1 if request.query_params.get("lang") == "en" else 0
    return Response([{"key": k, "title": v[lang]} for k, v in REPORTS.items()])


@api_view(["GET"])
def report_detail(request, key):
    params = request.query_params.dict()
    fmt = params.pop("export", "json")
    report = build(key, params, params.get("lang", "ar"))
    filename = f"{key}-{report['subtitle'].split(' | ')[-1].split(' ')[-1].replace('/', '-')}"
    if fmt == "xlsx":
        resp = HttpResponse(
            exports.to_xlsx(report),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        resp["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
        return resp
    if fmt == "pdf":
        pdf = exports.to_pdf(report)
        if pdf is None:  # WeasyPrint unavailable: printable HTML (browser "Save as PDF")
            return HttpResponse(exports.to_html(report, auto_print=True), content_type="text/html; charset=utf-8")
        resp = HttpResponse(pdf, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{filename}.pdf"'
        return resp
    if fmt == "html":
        return HttpResponse(exports.to_html(report, auto_print=True), content_type="text/html; charset=utf-8")
    return Response(report)


@api_view(["GET"])
def import_template(request):
    resp = HttpResponse(
        importer.template_xlsx(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = 'attachment; filename="import-template.xlsx"'
    return resp


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def import_data(request):
    f = request.FILES.get("file")
    if not f:
        raise ValidationError({"file": ["الملف مطلوب / File required"]})
    dry = str(request.data.get("dry_run", "")).lower() in ("1", "true", "yes")
    result = importer.import_workbook(f, dry_run=dry)
    if result["ok"] and not dry:
        class _Obj:  # minimal object for the audit log
            pk = None

            def __str__(self):
                return f"Excel import: {f.name}"
        audit(request, "import", _Obj(), result["stats"])
        notifications.invalidate()
    return Response(result, status=200 if result["ok"] else 400)
