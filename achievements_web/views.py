from django.shortcuts import render

from homepage import data


def achievement_list(request):
    return render(request, "achievements/list.html", {
        "achievements": data.achievement_rows(),
    })


def achievement_detail(request, achievement_id):
    item = data.find_or_404(data.achievements(), achievement_id)
    return render(request, "achievements/detail.html", {
        "item": data.achievement_rows([item])[0],
    })
