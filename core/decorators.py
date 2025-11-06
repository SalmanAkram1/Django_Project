from functools import wraps
from django.conf import settings
from django.http import HttpResponseForbidden


def check_permission(product_id: str, feature: str, permission: str):
	"""Decorator to check whether the current request user (and their role)
	has a given permission for a product feature.

	Looks up a mapping in settings.PRODUCT_FEATURE_ROLE_MAPPING with the shape:
	  {product_id: {feature: {permission: [allowed_role_names]}}}

	If the mapping or permission entry is missing, access is denied.
	"""

	def decorator(view_func):
		@wraps(view_func)
		def _wrapped(request, *args, **kwargs):
			user = getattr(request, 'user', None)

			# Resolve tenant (if middleware attaches it) or header
			tenant = getattr(request, 'tenant', None) or request.META.get('HTTP_X_TENANT')

			# Resolve role: prefer a Group name, then attribute `role`, else 'anonymous'
			role = 'anonymous'
			if user is not None and getattr(user, 'is_authenticated', False):
				groups = list(user.groups.all()) if hasattr(user, 'groups') else []
				if groups:
					role = groups[0].name
				else:
					role = getattr(user, 'role', 'user')

			mapping = getattr(settings, 'PRODUCT_FEATURE_ROLE_MAPPING', {})
			allowed_roles = mapping.get(product_id, {}).get(feature, {}).get(permission)

			if not allowed_roles:
				# Deny if the permission is not defined
				return HttpResponseForbidden('Permission denied')

			if role not in allowed_roles:
				return HttpResponseForbidden('Permission denied')

			# Passed checks
			return view_func(request, *args, **kwargs)

		return _wrapped

	return decorator
