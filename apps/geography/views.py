from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Region, District, School

@login_required
def api_get_districts(request):
    region_id = request.GET.get('region_id')
    districts = District.objects.filter(region_id=region_id).values('id', 'name_uz') if region_id else []
    return JsonResponse(list(districts), safe=False)

@login_required
def api_get_schools(request):
    district_id = request.GET.get('district_id')
    schools = School.objects.filter(district_id=district_id).values('id', 'name', 'code', 'residence_type') if district_id else []
    return JsonResponse(list(schools), safe=False)

@login_required
def geography_overview(request):
    regions = Region.objects.prefetch_related('districts__schools').all()
    total_regions = regions.count()
    total_districts = District.objects.count()
    total_schools = School.objects.count()
    return render(request, 'geography/overview.html', {
        'regions': regions,
        'total_regions': total_regions,
        'total_districts': total_districts,
        'total_schools': total_schools,
    })

