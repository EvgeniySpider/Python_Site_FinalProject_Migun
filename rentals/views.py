import logging
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import Http404, HttpRequest, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from ads.models import Ad

from .forms import RentalRequestForm, ReviewForm
from .models import RentalRequest, Review, Transaction

logger = logging.getLogger(__name__)


class ModerationView(View):
    def dispatch(self, request: HttpRequest, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        if not request.user.is_moderator:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get(self, request: HttpRequest, pk: int | None = None):
        if pk is not None:
            return redirect("ad_moderate")

        ads = (
            Ad.objects.filter(status=Ad.Status.PENDING, is_active=True)
            .select_related("author", "category")
            .order_by("created_at")
        )

        reviews = (
            Review.objects.filter(status=Review.Status.PENDING)
            .select_related("ad__category", "ad__author")
            .order_by("created_at")
        )

        return render(
            request, "rentals/moderate.html", {"ads": ads, "reviews": reviews}
        )

    def post(self, request: HttpRequest, pk: int | None = None):
        if pk is None:
            return redirect("ad_moderate")
        action = request.POST.get("action")

        if action in {"approve_ad", "reject_ad"}:
            ad = get_object_or_404(Ad, pk=pk, status=Ad.Status.PENDING)

            if action == "approve_ad":
                ad.status = Ad.Status.APPROVED
                ad.moderation_comment = ""
                messages.success(
                    request, f"Объявление «{ad.title}» одобрено и опубликовано."
                )
                logger.info(
                    "Модератор %s: action=%s для объекта #%s",
                    request.user.username,
                    action,
                    pk,
                )
            elif action == "reject_ad":
                comment = request.POST.get("comment_ad", "").strip()
                if not comment:
                    messages.warning(
                        request, "Необходимо указать причину отказа при отклонении."
                    )
                    return redirect("ad_moderate")

                ad.status = Ad.Status.REJECTED
                ad.moderation_comment = comment
                messages.warning(request, f"Объявление «{ad.title}» отклонено.")
                logger.info(
                    "Модератор %s: action=%s для объекта #%s",
                    request.user.username,
                    action,
                    pk,
                )

            ad.save(update_fields=["status", "moderation_comment", "updated_at"])

        elif action in {"approve_review", "reject_review"}:
            review = get_object_or_404(Review, pk=pk, status=Review.Status.PENDING)
            review_label = (
                f"«{review.review_title}»"
                if review.review_title
                else f"#{review.pk} к «{review.ad.title}»"
            )

            if action == "approve_review":
                review.status = Review.Status.APPROVED
                review.moderation_comment = ""
                messages.success(
                    request, f"Отзыв {review_label} одобрен и опубликован."
                )
                logger.info(
                    "Модератор %s: action=%s для объекта #%s",
                    request.user.username,
                    action,
                    pk,
                )

            elif action == "reject_review":
                comment = request.POST.get("comment_review", "").strip()
                if not comment:
                    messages.warning(
                        request, "Необходимо указать причину отказа при отклонении."
                    )
                    return redirect("ad_moderate")

                review.status = Review.Status.REJECTED
                review.moderation_comment = comment
                messages.warning(request, f"Отзыв {review_label} отклонён.")
                logger.info(
                    "Модератор %s: action=%s для объекта #%s",
                    request.user.username,
                    action,
                    pk,
                )

            review.save(update_fields=["status", "moderation_comment"])

        return redirect("ad_moderate")


class RentalRequestView(LoginRequiredMixin, View):
    def get(self, request: HttpRequest, pk: int):
        ad = get_object_or_404(Ad, pk=pk, status=Ad.Status.APPROVED, is_active=True)
        if ad.author == request.user:
            messages.warning(request, "Вы не можете забронировать своё объявление")
            return redirect(ad)

        initial_data = {
            "renter_phone": request.user.phone_number,
            "delivery_address": request.user.get_full_address(),
        }

        form = RentalRequestForm(initial=initial_data, ad=ad)

        context = {"form": form, "ad": ad}
        return render(request, "rentals/request.html", context)

    def post(self, request: HttpRequest, pk: int):
        ad = get_object_or_404(Ad, pk=pk, status=Ad.Status.APPROVED, is_active=True)
        if ad.author == request.user:
            messages.warning(request, "Вы не можете забронировать своё объявление")
            return redirect(ad)

        form = RentalRequestForm(request.POST, ad=ad)

        if not form.is_valid():
            messages.error(
                request, "Пожалуйста, исправьте ошибки в форме и повторите попытку"
            )
            context = {"form": form, "ad": ad}
            return render(request, "rentals/request.html", context)

        rental_request: RentalRequest = form.save(commit=False)
        rental_request.ad = ad
        rental_request.renter = request.user
        rental_request.status = RentalRequest.Status.PENDING

        rental_request.save()
        messages.success(
            request, f'Заявка о бронировании "{ad.title}" успешно отправлена'
        )
        logger.info(
            "Заявка #%s на объявление #%s создана пользователем %s",
            rental_request.pk,
            ad.pk,
            request.user.username,
        )

        return redirect("home")


class RentalRequestListView(LoginRequiredMixin, View):
    def get(self, request: HttpRequest, pk: int | None = None):
        if pk is not None:
            return redirect("ad_incoming_requests")

        incoming_requests = RentalRequest.objects.filter(
            ad__author=request.user, status=RentalRequest.Status.PENDING
        ).select_related("ad", "ad__category", "renter")

        outbound_requests = RentalRequest.objects.filter(
            renter=request.user
        ).select_related("ad", "ad__category", "ad__author", "transaction")

        status_map = {
            "outbound_in_progress": RentalRequest.Status.PENDING,
            "outbound_approved": RentalRequest.Status.APPROVED,
            "outbound_rejected": RentalRequest.Status.REJECTED,
            "outbound_cancelled": RentalRequest.Status.CANCELLED,
        }

        req_filter = request.GET.get("filter", "all")
        valid_filters = {"all", "incoming", "outbound", *status_map.keys()}
        if req_filter not in valid_filters:
            req_filter = "all"

        context = {"current_filter": req_filter}

        if req_filter in ("all", "incoming"):
            context["incoming_requests"] = incoming_requests
        if req_filter in ("all", "outbound"):
            context["outbound_requests"] = outbound_requests
        elif req_filter in status_map:
            context["outbound_requests"] = outbound_requests.filter(
                status=status_map[req_filter]
            )

        return render(request, "rentals/request_list.html", context)

    def post(self, request: HttpRequest, pk: int | None = None):
        if pk is None:
            return redirect("ad_incoming_requests")

        lessor_answer = request.POST.get("decision")
        if lessor_answer not in {
            "approve",
            "refuse",
            "successful_payment",
            "unsuccessful_payment",
        }:
            return redirect("ad_incoming_requests")

        with transaction.atomic():
            if lessor_answer in {"successful_payment", "unsuccessful_payment"}:
                try:
                    tx = (
                        Transaction.objects.select_related(
                            "rental_request", "rental_request__ad"
                        )
                        .select_for_update(of=("self",))
                        .get(
                            rental_request_id=pk,
                            rental_request__renter=request.user,
                        )
                    )
                except Transaction.DoesNotExist as exc:
                    raise Http404("Транзакция для оплаты не найдена.") from exc

                rental_object = tx.rental_request
                if (
                    rental_object.status != RentalRequest.Status.APPROVED
                    or tx.status != Transaction.Status.PENDING
                ):
                    messages.error(
                        request,
                        (
                            f"Операция невозможна: заявка в статусе "
                            f"«{rental_object.get_status_display()}», "
                            f"транзакция — «{tx.get_status_display()}»."
                        ),
                    )
                    return redirect("ad_incoming_requests")

                if lessor_answer == "unsuccessful_payment":
                    tx.status = Transaction.Status.FAILURE
                    tx.save(update_fields=["status"])
                    rental_object.status = RentalRequest.Status.CANCELLED
                    rental_object.save(update_fields=["status", "updated_at"])
                    messages.warning(
                        request,
                        f"Вы отменили оплату аренды «{rental_object.ad.title}». Заявка отменена.",
                    )
                    logger.info(
                        "Пользователь %s выполнил действие %s по заявке #%s",
                        request.user.username,
                        lessor_answer,
                        pk,
                    )
                else:
                    tx.status = Transaction.Status.SUCCESS
                    tx.save(update_fields=["status"])
                    messages.success(
                        request,
                        f"Оплата аренды «{rental_object.ad.title}» на сумму {tx.amount} ₽ прошла успешно!",
                    )
                    logger.info(
                        "Пользователь %s выполнил действие %s по заявке #%s",
                        request.user.username,
                        lessor_answer,
                        pk,
                    )

                return redirect("ad_incoming_requests")

            elif lessor_answer in {"approve", "refuse"}:
                try:
                    rental_object = (
                        RentalRequest.objects.select_related("ad", "renter")
                        .select_for_update(of=("self",))
                        .get(pk=pk, ad__author=request.user)
                    )
                except RentalRequest.DoesNotExist as exc:
                    raise Http404("Заявка на аренду не найдена.") from exc

                if rental_object.status != RentalRequest.Status.PENDING:
                    messages.error(
                        request,
                        f"Заявка на аренду уже находится в статусе «{rental_object.get_status_display()}».",
                    )
                    return redirect("ad_incoming_requests")

                if lessor_answer == "refuse":
                    rental_object.status = RentalRequest.Status.REJECTED
                    rental_object.save(update_fields=["status", "updated_at"])
                    messages.warning(
                        request,
                        (
                            f"Вы отказали в аренде «{rental_object.ad.title}» "
                            f"({rental_object.start_date:%d.%m.%Y}–{rental_object.end_date:%d.%m.%Y}, "
                            f"{rental_object.quantity} шт.)."
                        ),
                    )
                    logger.info(
                        "Пользователь %s выполнил действие %s по заявке #%s",
                        request.user.username,
                        lessor_answer,
                        pk,
                    )
                else:
                    rental_object.status = RentalRequest.Status.APPROVED
                    rental_object.save(update_fields=["status", "updated_at"])
                    Transaction.objects.create(
                        rental_request=rental_object,
                        amount=rental_object.total_price,
                        rental_days=rental_object.rental_days,
                        status=Transaction.Status.PENDING,
                    )
                    messages.success(
                        request,
                        f"Заявка на «{rental_object.ad.title}» одобрена! Ожидается оплата {rental_object.total_price} ₽.",
                    )
                    logger.info(
                        "Пользователь %s выполнил действие %s по заявке #%s",
                        request.user.username,
                        lessor_answer,
                        pk,
                    )

                return redirect("ad_incoming_requests")


class ReviewView(LoginRequiredMixin, View):
    def get_review_deal_status(self, ad: Ad, user) -> str | None:
        """Возвращает статус сделки для отзыва или None, если отзыв оставлять нельзя."""
        base_qs = RentalRequest.objects.filter(ad=ad, renter=user)

        # 1. Есть хотя бы одна оплаченная сделка -> «Сделка состоялась»
        if base_qs.filter(
            status=RentalRequest.Status.APPROVED,
            transaction__status=Transaction.Status.SUCCESS,
        ).exists():
            return Review.DealStatus.COMPLETED

        # 2. Иначе проверяем условия для «Сделка не состоялась»
        cutoff = timezone.now() - timedelta(hours=24)
        has_interaction = base_qs.filter(
            Q(
                status__in=[
                    RentalRequest.Status.REJECTED,
                    RentalRequest.Status.CANCELLED,
                ]
            )
            | Q(
                status=RentalRequest.Status.APPROVED,
                transaction__status=Transaction.Status.FAILURE,
            )
            | Q(status=RentalRequest.Status.PENDING, created_at__lte=cutoff)
        ).exists()

        if has_interaction:
            return Review.DealStatus.NOT_COMPLETED

        return None

    def _validate_review_access(
        self, request: HttpRequest, pk: int
    ) -> HttpResponseRedirect | tuple[Ad, str]:
        ad = get_object_or_404(Ad, pk=pk)

        if ad.author == request.user:
            messages.warning(
                request, "Нельзя оставить отзыв на собственное объявление."
            )
            return redirect(ad)

        if Review.objects.filter(ad=ad, author=request.user).exists():
            messages.warning(request, "Вы уже оставляли отзыв на это объявление.")
            return redirect(ad)

        deal_status = self.get_review_deal_status(ad, request.user)
        if deal_status is None:
            messages.error(
                request,
                "Отзыв можно оставить после оплаты сделки, отказа владельца или спустя 24 часа ожидания.",
            )
            return redirect(ad)

        return (ad, deal_status)

    def get(self, request: HttpRequest, pk: int):
        result = self._validate_review_access(request, pk)
        if isinstance(result, HttpResponseRedirect):
            return result
        ad, deal_status = result

        form = ReviewForm()

        context = {"form": form, "ad": ad, "deal_status": deal_status}

        return render(request, "rentals/review.html", context)

    def post(self, request: HttpRequest, pk: int):

        result = self._validate_review_access(request, pk)
        if isinstance(result, HttpResponseRedirect):
            return result
        ad, deal_status = result

        form = ReviewForm(request.POST)
        if not form.is_valid():
            context = {"form": form, "ad": ad, "deal_status": deal_status}
            messages.error(
                request, "Пожалуйста, исправьте ошибки в форме и повторите попытку"
            )
            return render(request, "rentals/review.html", context)

        review: Review = form.save(commit=False)
        review.ad = ad
        review.author = request.user
        review.deal_status = deal_status
        review.status = Review.Status.PENDING

        try:
            review.save()
        except IntegrityError:
            messages.warning(request, "Вы уже оставляли отзыв на это объявление.")
            logger.warning(
                "Пользователь %s оставил отзыв #%s к объявлению #%s",
                request.user.username,
                review.pk,
                ad.pk,
            )
            return redirect(ad)

        messages.success(
            request,
            f"Спасибо! Ваш отзыв на «{ad.title}» отправлен на модерацию.",
        )
        logger.info(
            "Пользователь %s оставил отзыв #%s к объявлению #%s",
            request.user.username,
            review.pk,
            ad.pk,
        )
        return redirect(ad)


class DeleteUpdateReviewView(LoginRequiredMixin, View):
    def get(self, request: HttpRequest, pk: int):
        review_object = get_object_or_404(
            Review.objects.select_related("ad__category"),
            pk=pk,
            author=request.user,
        )
        action = request.GET.get("action")

        if action not in {"edit", "delete"}:
            return redirect(review_object.ad)

        context = {"review_object": review_object}
        if action == "delete":
            context["is_delete"] = True
        else:
            context["form"] = ReviewForm(instance=review_object)

        return render(request, "rentals/review_delete_or_update.html", context)

    def post(self, request: HttpRequest, pk: int):
        review_object = get_object_or_404(
            Review.objects.select_related("ad__category"),
            pk=pk,
            author=request.user,
        )
        ad = review_object.ad
        action = request.POST.get("decision")

        if action not in {"approve_del", "approve_upd"}:
            return redirect(ad)

        if action == "approve_del":
            logger.info(
                "Пользователь %s удалил отзыв #%s у объявления #%s",
                request.user.username,
                review_object.pk,
                ad.pk,
            )
            review_object.delete()
            messages.success(request, "Вы успешно удалили ваш отзыв.")

        elif action == "approve_upd":
            form = ReviewForm(request.POST, instance=review_object)
            if not form.is_valid():
                messages.error(
                    request,
                    "Пожалуйста, исправьте ошибки в форме и повторите попытку.",
                )
                return render(
                    request,
                    "rentals/review_delete_or_update.html",
                    {"review_object": review_object, "form": form},
                )

            if form.has_changed():
                changed_review: Review = form.save(commit=False)
                changed_review.status = Review.Status.PENDING
                changed_review.moderation_comment = ""
                changed_review.save()
                messages.success(
                    request,
                    "Отзыв обновлён и отправлен на повторную модерацию.",
                )
                logger.info(
                    "Пользователь %s обновил отзыв #%s у объявления #%s",
                    request.user.username,
                    changed_review.pk,
                    ad.pk,
                )
            else:
                messages.info(request, "Отзыв остался прежним.")

        return redirect(ad)
