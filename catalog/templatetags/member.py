"""상품 목록 표의 회원가 칸에 쓰는 템플릿 필터.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
"""

from django import template
from django.conf import settings

register = template.Library()


@register.simple_tag
def member_rate(tier):
    """회원 등급에 적용하는 할인율(%). 설정을 읽는 유일한 곳이라 회원가와 헤더 배너가 같은 값을 쓴다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 회원가(원)를 계산한다. 목록 · 상세 · 장바구니 · 주문이 함께 쓴다."""
    discounted = price * (100 - member_rate(tier)) // 100
    return discounted - discounted % 10  # 10원 미만 버림
