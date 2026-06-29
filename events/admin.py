from django.contrib import admin

from .models import Asset, RFIDTag, Event, ProcessingMetrics, Location


class RFIDTagInline(admin.TabularInline):
    model = RFIDTag
    extra = 0
    readonly_fields = ("epc", "created_at")


class EventInline(admin.TabularInline):
    model = Event
    extra = 0
    readonly_fields = (
        "tag", "location", "timestamp", "received_at",
        "protocol", "processing_latency_ms", "is_duplicate",
    )
    can_delete = False
    max_num = 20


class ProcessingMetricsInline(admin.StackedInline):
    model = ProcessingMetrics
    extra = 0
    readonly_fields = (
        "processing_start", "processing_end",
        "duplicate_check_time_ms", "storage_time_ms", "total_time_ms",
    )
    can_delete = False


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at", "updated_at")
    search_fields = ("name",)
    inlines = [RFIDTagInline]


@admin.register(RFIDTag)
class RFIDTagAdmin(admin.ModelAdmin):
    list_display = ("epc", "asset", "created_at")
    list_select_related = ("asset",)
    search_fields = ("epc",)
    list_filter = ("created_at",)
    inlines = [EventInline]


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = (
        "id", "tag", "location", "timestamp", "received_at",
        "protocol", "processing_latency_ms", "is_duplicate",
    )
    list_select_related = ("tag", "tag__asset", "location")
    list_filter = ("protocol", "is_duplicate", "received_at")
    search_fields = ("tag__epc", "location__name")
    date_hierarchy = "received_at"
    inlines = [ProcessingMetricsInline]
    readonly_fields = (
        "tag", "location", "timestamp", "received_at",
        "protocol", "processing_latency_ms", "is_duplicate",
        "duplicate_of", "raw_payload",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(ProcessingMetrics)
class ProcessingMetricsAdmin(admin.ModelAdmin):
    list_display = (
        "event", "total_time_ms", "duplicate_check_time_ms",
        "storage_time_ms", "processing_start",
    )
    list_select_related = ("event__tag",)
    readonly_fields = (
        "event", "processing_start", "processing_end",
        "duplicate_check_time_ms", "storage_time_ms", "total_time_ms",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
