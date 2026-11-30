"""Shared fixtures live in the package (``petstore_qa.testing``) so both test trees and
scripts use the same code path. Rules are enforced by the ``petstore_qa`` pytest plugin."""

pytest_plugins = ["petstore_qa.testing"]
