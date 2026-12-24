# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE
"""HTTP session for URLs that a user gives. It connects only to public addresses."""

import ipaddress
import socket
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.connection import HTTPConnection, HTTPSConnection
from urllib3.connectionpool import HTTPConnectionPool, HTTPSConnectionPool

import frappe
from frappe import _

# (connect, read) in seconds. The read value is the time between bytes, not the total time.
SAFE_REQUEST_TIMEOUT = (10, 60)


class BlockedRequest(frappe.ValidationError):
	pass


def get_safe_request_session() -> requests.Session:
	session = requests.Session()
	# a proxy from the environment would hide the real address from the check
	session.trust_env = False
	session.mount("http://", PublicAddressAdapter())
	session.mount("https://", PublicAddressAdapter())
	return session


def validate_public_address(address: str):
	if not ipaddress.ip_address(address).is_global:
		raise BlockedRequest(_("Requests to internal network addresses are not permitted"))


class PublicAddressConnectionMixin:
	def _new_conn(self):
		connection = super()._new_conn()
		try:
			# Check the connected address. DNS can give a different answer after an earlier check.
			validate_public_address(connection.getpeername()[0])
		except Exception:
			connection.close()
			raise
		return connection


class PublicHTTPConnection(PublicAddressConnectionMixin, HTTPConnection):
	pass


class PublicHTTPSConnection(PublicAddressConnectionMixin, HTTPSConnection):
	pass


class PublicHTTPConnectionPool(HTTPConnectionPool):
	ConnectionCls = PublicHTTPConnection


class PublicHTTPSConnectionPool(HTTPSConnectionPool):
	ConnectionCls = PublicHTTPSConnection


class PublicAddressAdapter(HTTPAdapter):
	def init_poolmanager(self, *args, **kwargs):
		super().init_poolmanager(*args, **kwargs)
		self.poolmanager.pool_classes_by_scheme = {
			"http": PublicHTTPConnectionPool,
			"https": PublicHTTPSConnectionPool,
		}

	def send(self, request, **kwargs):
		# requests calls this for each redirect too, so no internal port gets a connection
		validate_resolved_addresses(request.url)
		return super().send(request, **kwargs)


def validate_resolved_addresses(url: str):
	parsed_url = urlparse(url)
	try:
		addresses = socket.getaddrinfo(parsed_url.hostname, parsed_url.port, proto=socket.IPPROTO_TCP)
	except (socket.gaierror, ValueError):
		raise BlockedRequest(_("Could not resolve host: {0}").format(parsed_url.hostname))

	for address in addresses:
		validate_public_address(address[4][0])
