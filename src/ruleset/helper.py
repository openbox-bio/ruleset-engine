import sys
import pandas as pd
import re
from dateutil.parser import parse
from datetime import datetime, timedelta
from pandas._libs.parsers import STR_NA_VALUES
from collections import defaultdict
from decimal import *

# Format name -> strptime pattern. Keys must match DATETIME_FORMAT_REGEX. The regex enforces
# the zero-padded, fixed-width shape; strptime then enforces real calendar/clock values.
DATETIME_STRPTIME_FORMAT = {
	"YYYY": "%Y",
	"YYYY-MM-DD": "%Y-%m-%d",
	"MM-DD-YYYY": "%m-%d-%Y",
	"DD-MM-YYYY": "%d-%m-%Y",
	"YYYY/MM/DD": "%Y/%m/%d",
	"MM/DD/YYYY": "%m/%d/%Y",
	"DD/MM/YYYY": "%d/%m/%Y",
	"YYYY.MM.DD": "%Y.%m.%d",
	"MM.DD.YYYY": "%m.%d.%Y",
	"DD.MM.YYYY": "%d.%m.%Y",
	"YYYYMMDD": "%Y%m%d",
	"HH:mm:ss": "%H:%M:%S",
	"HH:mm": "%H:%M",
	"hh:mm:ss AM/PM": "%I:%M:%S %p",
	"hh:mm AM/PM": "%I:%M %p",
	"HHmmss": "%H%M%S",
	"YYYY-MM-DD HH:mm:ss": "%Y-%m-%d %H:%M:%S",
	"YYYY-MM-DDTHH:mm:ss": "%Y-%m-%dT%H:%M:%S",
	"YYYY-MM-DD HH:mm": "%Y-%m-%d %H:%M",
	"YYYY-MM-DDTHH:mm": "%Y-%m-%dT%H:%M",
	"DD/MM/YYYY HH:mm:ss": "%d/%m/%Y %H:%M:%S",
	"MM-DD-YYYY hh:mm:ss AM/PM": "%m-%d-%Y %I:%M:%S %p",
	"YYYY/MM/DD HH:mm:ss": "%Y/%m/%d %H:%M:%S",
	"YYYY-MM-DDTHH:mm:ss.sssZ": "%Y-%m-%dT%H:%M:%S.%f%z",
	"YYYY-MM-DDTHH:mm:ss+hh:mm": "%Y-%m-%dT%H:%M:%S%z"
	}

DATETIME_FORMAT_REGEX = {
	"YYYY": r"^\d{4}$",
	"YYYY-MM-DD": r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[1-2][0-9]|3[0-1])$",
	"MM-DD-YYYY": r"^(0[1-9]|1[0-2])-(0[1-9]|[1-2][0-9]|3[0-1])-\d{4}$",
	"DD-MM-YYYY": r"^(0[1-9]|[1-2][0-9]|3[0-1])-(0[1-9]|1[0-2])-\d{4}$",
	"YYYY/MM/DD": r"^\d{4}/(0[1-9]|1[0-2])/(0[1-9]|[1-2][0-9]|3[0-1])$",
	"MM/DD/YYYY": r"^(0[1-9]|1[0-2])/(0[1-9]|[1-2][0-9]|3[0-1])/\d{4}$",
	"DD/MM/YYYY": r"^(0[1-9]|[1-2][0-9]|3[0-1])/(0[1-9]|1[0-2])/\d{4}$",
	"YYYY.MM.DD": r"^\d{4}\.(0[1-9]|1[0-2])\.(0[1-9]|[1-2][0-9]|3[0-1])$",
	"MM.DD.YYYY": r"^(0[1-9]|1[0-2])\.(0[1-9]|[1-2][0-9]|3[0-1])\.\d{4}$",
	"DD.MM.YYYY": r"^(0[1-9]|[1-2][0-9]|3[0-1])\.(0[1-9]|1[0-2])\.\d{4}$",
	"YYYYMMDD": r"^\d{4}(0[1-9]|1[0-2])(0[1-9]|[1-2][0-9]|3[0-1])$",
	"HH:mm:ss": r"^([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]$",
	"HH:mm": r"^([01][0-9]|2[0-3]):[0-5][0-9]$",
	"hh:mm:ss AM/PM": r"^(0[1-9]|1[0-2]):[0-5][0-9]:[0-5][0-9] (AM|PM)$",
	"hh:mm AM/PM": r"^(0[1-9]|1[0-2]):[0-5][0-9] (AM|PM)$",
	"HHmmss": r"^([01][0-9]|2[0-3])[0-5][0-9][0-5][0-9]$",
	"YYYY-MM-DD HH:mm:ss": r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[1-2][0-9]|3[0-1]) ([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]$",
	"YYYY-MM-DDTHH:mm:ss": r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[1-2][0-9]|3[0-1])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]$",
	"YYYY-MM-DD HH:mm": r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[1-2][0-9]|3[0-1]) ([01][0-9]|2[0-3]):[0-5][0-9]$",
	"YYYY-MM-DDTHH:mm": r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[1-2][0-9]|3[0-1])T([01][0-9]|2[0-3]):[0-5][0-9]$",
	"DD/MM/YYYY HH:mm:ss": r"^(0[1-9]|[1-2][0-9]|3[0-1])/(0[1-9]|1[0-2])/\d{4} ([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]$",
	"MM-DD-YYYY hh:mm:ss AM/PM": r"^(0[1-9]|1[0-2])-(0[1-9]|[1-2][0-9]|3[0-1])-\d{4} (0[1-9]|1[0-2]):[0-5][0-9]:[0-5][0-9] (AM|PM)$",
	"YYYY/MM/DD HH:mm:ss": r"^\d{4}/(0[1-9]|1[0-2])/(0[1-9]|[1-2][0-9]|3[0-1]) ([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]$",
	"YYYY-MM-DDTHH:mm:ss.sssZ": r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[1-2][0-9]|3[0-1])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]\.\d{3}Z$",
	"YYYY-MM-DDTHH:mm:ss+hh:mm": r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[1-2][0-9]|3[0-1])T([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]\+([01][0-9]|2[0-3]):[0-5][0-9]$"
	}

# Compile once instead of on every call
_DATETIME_FORMAT_COMPILED = {fmt: re.compile(pattern) for fmt, pattern in DATETIME_FORMAT_REGEX.items()}

def _try_parse_datetime(test_value, format_name):
	'''
	Parses a string with one specific format.

	Args:
		test_value (str): The string to parse.
		format_name (str): A key of DATETIME_STRPTIME_FORMAT.

	Returns:
		datetime: The parsed value, or None if the string is not a real date/time in this format.
	'''
	if not _DATETIME_FORMAT_COMPILED[format_name].fullmatch(test_value):
		return None
	try:
		# strptime rejects nonsensical values such as 30-02-2024 or hour 24
		return datetime.strptime(test_value, DATETIME_STRPTIME_FORMAT[format_name])
	except ValueError:
		return None

def _parse_datetime(test_value, format_name, label):
	'''
	Validates a date-time string and parses it in every format it is valid for, or only in the given format.

	Args:
		test_value (str): The string to validate and parse.
		format_name (str): A key of DATETIME_STRPTIME_FORMAT, or None to try every supported format.
		label (str): Name used in error messages, e.g. "test value".

	Returns:
		tuple: (candidates, error). candidates is a dict of {format name: parsed datetime} with one entry for each format the value is valid in, error is None on success. On failure candidates is an empty dict and error is the error message.
	'''
	if not isinstance(test_value, str) or not test_value:
		return {}, f"{label} is not a non-empty string"

	if format_name is not None:
		parsed = _try_parse_datetime(test_value, format_name)
		if parsed is None:
			return {}, f"{label} '{test_value}' does not match format {format_name} or is not a real date/time"
		return {format_name: parsed}, None

	candidates = {}
	for name in DATETIME_STRPTIME_FORMAT:
		parsed = _try_parse_datetime(test_value, name)
		if parsed is not None:
			candidates[name] = parsed
	if not candidates:
		return {}, f"{label} '{test_value}' matches no supported format or is not a real date/time"
	return candidates, None

def _compare_datetimes(test_value, reference_value, input_format=None):
	'''
	Compares two date-time strings. Both values are always validated first, and they are compared only if they are in the same format. Never raises for bad data.

	Args:
		test_value (str): The date-time value to check.
		reference_value (str): The date-time value to compare against.
		input_format (str): The format both values must be in, a key of DATETIME_STRPTIME_FORMAT. Needed to resolve ambiguous values such as '05-04-2026', otherwise the format is auto-detected.

	Returns:
		tuple: (result, errors). result is "before", "equal" or "after" (test relative to reference), or None if the values could not be compared. errors is a list of every error message generated (empty on success).
	'''
	errors = []
	format_name = None
	if input_format is not None:
		format_name = input_format.strip('"')
		if format_name not in DATETIME_STRPTIME_FORMAT:
			errors.append(f"format '{input_format}' is not supported")
			format_name = None

	# Always validate both values, so every problem is reported together
	test_candidates, error = _parse_datetime(test_value, format_name, "test value")
	if error:
		errors.append(error)
	reference_candidates, error = _parse_datetime(reference_value, format_name, "reference value")
	if error:
		errors.append(error)
	if errors:
		return None, errors

	# Compare only if both values are valid in at least one common format
	shared_formats = [name for name in test_candidates if name in reference_candidates]
	if not shared_formats:
		test_formats = ", ".join(test_candidates)
		reference_formats = ", ".join(reference_candidates)
		return None, [f"test value '{test_value}' ({test_formats}) and reference value '{reference_value}' ({reference_formats}) are not in the same format"]

	# A value can fit several formats (05-04-2026 is MM-DD or DD-MM), so compare under each
	# shared format. Accept only if they all agree, otherwise an explicit format is required.
	outcomes = set()
	for name in shared_formats:
		if test_candidates[name] < reference_candidates[name]:
			outcomes.add("before")
		elif test_candidates[name] > reference_candidates[name]:
			outcomes.add("after")
		else:
			outcomes.add("equal")
	if len(outcomes) > 1:
		names = ", ".join(shared_formats)
		return None, [f"test value '{test_value}' and reference value '{reference_value}' are ambiguous (both valid as {names}, with different results); pass an explicit input_format"]
	return outcomes.pop(), []


def is_valid_format(test_value, input_format, **kwargs):
	'''
	Validates whether a string matches a specified format. Null values return False.
	Args: 
		test_value (str): The input to check. Can be a string or any value.
		input_format (str): The format to check against. Must be one of the keys in DATETIME_FORMAT_REGEX.

	Returns:
		bool: True if the input matches the specified format, False otherwise.
	'''
	if not isinstance(test_value, str) or pd.isnull(test_value):
		return False
	pattern = _DATETIME_FORMAT_COMPILED.get(input_format.strip('"'))
	return bool(pattern and pattern.fullmatch(test_value))

def is_datetime(test_value, **kwargs):
	'''
	Validates whether a string matches ANY supported date/time format.
	Nonsensical values (e.g. 31-38-2024) and nulls return False.
	Args:
		test_value (str): The input to check. Can be a string or any value.

	Returns:
		bool: True if the input matches any supported date/time format, False otherwise.
	Optional kwarg:
		exclude (iterable of str): format names to skip, e.g. ("YYYY", "HHmmss").
	'''
	if not isinstance(test_value, str) or pd.isnull(test_value):
		return False
	exclude = set(kwargs.get("exclude", ()))
	return any(
		pattern.fullmatch(test_value)
		for fmt, pattern in _DATETIME_FORMAT_COMPILED.items()
		if fmt not in exclude
	)

def is_floating_point(test_value, **kwargs):
	'''
	Checks if given input string represents a floating-point number. Null strings and Booleans return False.
	Thousands separator is taken in to account if it is passed as a 'separator' parameter.

	Args:
		test_value (str): The input to check. Can be a string or any value.

	Returns:
		bool: True if the input represents a floating-point number, False otherwise.
	'''
	if pd.isnull(test_value) or isinstance(test_value, bool) or isinstance(test_value, datetime):
		return False
	else:
		test_value_string = str(test_value)
		if 'separator' in kwargs:
			test_value_string = test_value_string.replace(kwargs['separator'], "")
		integer_pattern = r'^[-+]?\d*\.\d+$'
		return bool(re.match(integer_pattern, test_value_string))

def is_integer(test_value, **kwargs):
	'''
	Checks if given input string represents an integer. Null strings, Booleans, Date-time objects return False.
	Thousands separator is taken in to account if it is passed as a 'separator' parameter.

	Args:
		test_value (str): The input to check. Can be a string or any value.

	Returns:
		bool: True if the input represents an integer, False otherwise.
	'''
	if pd.isnull(test_value) or isinstance(test_value, bool) or isinstance(test_value, datetime):
		return False
	else:
		test_value_string = str(test_value)
		if 'separator' in kwargs:
			test_value_string = test_value_string.replace(kwargs['separator'], "")
		integer_pattern = r'^[-+]?\d+$'
		return bool(re.match(integer_pattern, test_value_string))

def is_numeric(test_value, **kwargs):
	'''
	Checks if given input string represents a number. Null strings, Booleans, Date-time objects return False.
	Thousands separator is taken in to account if it is passed as a 'separator' parameter.

	Args:
		test_value (str): The input to check. Can be a string or any value.

	Returns:
		bool: True if the input represents a number, False otherwise.
	'''
	if pd.isnull(test_value) or isinstance(test_value, bool) or isinstance(test_value, datetime):
		return False
	else:
		try:
			float(test_value)
			return True
		except (ValueError, TypeError):
			return False

def is_equal_to(test_value, reference_value, tolerance_input, **kwargs):
	'''
	Compares two values to check if they are equal after converting both to Decimal objects. Null values return False.
	If conversion fails function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise equality of column values.

	Args:
		test_value (str ): The first value to compare.
		reference_value (str): The second value to compare.
		tolerance_input (str): The level of tolerance at which to compare the two numbers, default = 0.001.

	Returns:
		bool: True if both values are equal after conversion to decimal objects, False otherwise.
	'''
	if not pd.isnull(test_value) and not pd.isnull(reference_value):
		try:
			test_value_decimal = Decimal(test_value)
			reference_value_decimal = Decimal(reference_value)
			tolerance = Decimal(tolerance_input)
			return abs(test_value_decimal - reference_value_decimal) <= tolerance
		except:
			return False
	else:
		return False

def is_not_equal_to(test_value, reference_value, tolerance_input, **kwargs):
	'''
	Compares two values to check if they are equal after converting both to Decimal objects. Null values return False.
	If conversion fails function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise equality of column values.

	Args:
		test_value (str ): The first value to compare.
		reference_value (str): The second value to compare.
		tolerance_input (str): The level of tolerance at which to compare the two number, default = 0.001.

	Returns:
		bool: True if test value is not equal to reference value after conversion to decimal objects, False otherwise.
	'''
	if not pd.isnull(test_value) and not pd.isnull(reference_value):
		try:
			test_value_decimal = Decimal(test_value)
			reference_value_decimal = Decimal(reference_value)
			tolerance = Decimal(tolerance_input)
			
			return abs(test_value_decimal - reference_value_decimal) > tolerance
		except:
			return False
	else:
		return False

def is_greater_than(test_value, reference_value, tolerance_input, **kwargs):
	'''
	Compares two values to check if test value is greater than reference value after converting both to Decimal objects. Null values return `False`.
	If conversion fails function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise equality of column values.

	Args:
		test_value (str): The first value to compare.
		reference_value (str): The second value to compare.
		tolerance_input (str): The level of tolerance at which to compare the two number, default = 0.001.

	Returns:
		bool: True if inequality condition holds after conversion to decimal objects, False otherwise.
	'''
	if not pd.isnull(test_value) and not pd.isnull(reference_value):
		try:
			test_value_decimal = Decimal(test_value)
			reference_value_decimal = Decimal(reference_value)
			tolerance = Decimal(tolerance_input)
			return (test_value_decimal - reference_value_decimal) > tolerance
		except:
			return False
	else:
		return False

def is_greater_than_or_equal_to(test_value, reference_value, tolerance_input, **kwargs):
	'''
	Compares two values to check if test value is greater than or equal to reference value after converting both to Decimal objects. Null values return `False`.
	If conversion fails function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise equality of column values.

	Args:
		test_value (str): The first value to compare.
		reference_value (str): The second value to compare.
		tolerance_input (str): The level of tolerance at which to compare the two number, default = 0.001.

	Returns:
		bool: True if inequality condition holds after conversion to decimal objects, False otherwise.
	'''
	if not pd.isnull(test_value) and not pd.isnull(reference_value):
		try:
			test_value_decimal = Decimal(test_value)
			reference_value_decimal = Decimal(reference_value)
			tolerance = Decimal(tolerance_input)
			return (test_value_decimal >=  reference_value_decimal - tolerance)
		except:
			return False
	else:
		return False

def is_less_than(test_value, reference_value, tolerance_input, **kwargs):
	'''
	Compares two values to check if test value is less than reference value after converting both to Decimal objects. Null values are ignored.
	If conversion fails function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise equality of column values.

	Args:
		test_value (str): The first value to compare.
		reference_value (str): The second value to compare.
		tolerance_input (str): The level of tolerance at which to compare the two number, default = 0.001.

	Returns:
		bool: True if inequality condition holds after conversion to decimal objects, False otherwise.
	'''
	if not pd.isnull(test_value) and not pd.isnull(reference_value):
		try:
			test_value_decimal = Decimal(test_value)
			reference_value_decimal = Decimal(reference_value)
			tolerance = Decimal(tolerance_input)
			return (test_value_decimal < reference_value_decimal - tolerance)
		except:
			return False
	else:
		return False

def is_less_than_or_equal_to(test_value, reference_value, tolerance_input, **kwargs):
	'''
	Compares two values to check if test value is less than or equal to reference value after converting both to Decimal objects. Null values are ignored.
	If conversion fails function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise equality of column values.

	Args:
		test_value (str or numeric): The first value to compare.
		reference_value (str or numeric): The second value to compare.
		tolerance_input (str): The level of tolerance at which to compare the two number, default = 0.001.

	Returns:
		bool: True if inequality condition holds after conversion to decimal objects, False otherwise.
	'''
	if not pd.isnull(test_value) and not pd.isnull(reference_value):
		try:
			test_value_decimal = Decimal(test_value)
			reference_value_decimal = Decimal(reference_value)
			tolerance = Decimal(tolerance_input)
			return (test_value_decimal <= reference_value_decimal + tolerance)
		except:
			return False
	else:
		return False

def is_scientific_notation(test_value, **kwargs):
	'''
	Checks if given input string represents a number in scientific notation. Null strings, Booleans and date-time objects return False.

	Args:
		test_value (str): The input to check. Can be a string or any value.

	Returns:
		bool: True if the input represents a number in scientific notation, False otherwise.
	'''
	if not pd.isnull(test_value) or not isinstance(test_value, bool) or not isinstance(test_value, datetime):
		test_value_string = str(test_value)
		scientific_notation_pattern = r'^[+-]?\d+(\.\d+)?[eE][+-]?\d+$'
		return bool(re.match(scientific_notation_pattern, test_value_string))
	else:
		return False

def is_complex(test_value, **kwargs):
	'''
	Checks if given input string represents a complex number. Null strings, Booleans and date-time objects return False.

	Args:
		test_value (str): The input to check. Can be a string or any value.

	Returns:
		bool: True if the input represents a complex number, False otherwise.
	'''
	
	if not pd.isnull(test_value) or not isinstance(test_value, bool) or not isinstance(test_value, datetime):
		test_value_string = str(test_value)
		complex_number_pattern = r'^[+-]?(\d+(\.\d+)?|(\.\d+))[+-](\d+(\.\d+)?|(\.\d+))j$'
		return bool(re.match(complex_number_pattern, test_value_string))
	else:
		return False

def is_string(test_value, **kwargs):
	'''
	Checks if given input string represents a non-numerical, non-boolean, non-date-time string. Null strings return False.
	
	Args:
		test_value (str): The input to check. Can be a string or any value.

	Returns:
		bool: True if the input represents a non-numerical, non-boolean, non-date-time string, False otherwise.
	'''
	if not pd.isnull(test_value):
		if is_integer(test_value):
			return False
		elif is_floating_point(test_value):
			return False
		elif is_datetime(str(test_value)):
			return False
		elif is_scientific_notation(test_value):
			return False
		elif is_complex(test_value):
			return False
		elif is_boolean(test_value):
			return False
		elif isinstance(test_value, str):
			return True
	else:
		return False

def is_boolean(test_value, **kwargs):
	'''
	Checks if given input string represents a boolean value. Check is performed only on strings with non-null values. Null strings return False.

	Args:
		test_value (str): The input to check. Can be a string or any value.

	Returns:
		bool: True if the input represents a boolean value, False otherwise.
	'''
	if not pd.isnull(test_value):
		return test_value in ['True', 'False', 'true', 'false', 'TRUE', 'FALSE']
	else:
		return False

def count_significant_digits(test_value):
	'''
	Returns the number of significant digits for a numeric value. 

	Args:
		test_value (str): The input to check, a numeric value.

	Returns:
		int: The number of significant digits in the input numeric value.
	'''
	if float(test_value) == 0.0:
		return 0
	
	# Convert to string and remove leading/trailing zeros and decimal point
	try:
		str_num = test_value.strip().lower()

		#remove signficand from exponent
		if 'e' in str_num:
			str_num = str_num.split('e')[0]

		#remove sign
		str_num = str_num.lstrip('+-')

		#For decimal number do..
		if '.' in str_num:
			str_num = str_num.replace('.', '')
			str_num = str_num.lstrip('0')
			return len(str_num)
		#For integer do...
		else:
			#remove leading zeros
			str_num = str_num.lstrip('0')

			#remove trailing zeros (not significant without decimal point)
			str_num = str_num.rstrip('0')
			return len(str_num)

	except (ValueError, TypeError):
		return 0

def count_decimal_places(test_value):
	'''
	Returns the number of decimal places for a numeric value. 

	Args:
		test_value (float, int): The input to check, a numeric value.

	Returns:
		int: The number of decimal places in the input numeric value.
	'''
	str_num = str(test_value)
	if '.' in str_num:
		return len(str_num.split('.')[1])
	return 0

def is_datetime_equal_to(test_value, reference_value, input_format=None, **kwargs):
	'''
	Compares two date-time values to check if they are equal. Both values are always validated and are compared only if they are in the same format. Null values return False.
	If either value is not a real date/time, the two are not in the same format, or the format is ambiguous (e.g. '05-04-2026' without an input_format) function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise equality of column values.

	Args:
		test_value (str): The first value to compare.
		reference_value (str): The second value to compare.
		input_format (str): The format both values must be in, a key of DATETIME_FORMAT_REGEX. Auto-detected if not given.

	Optional kwargs:
		return_errors (bool): If True, returns a tuple (result, errors) where errors is the list of error messages generated by the helper functions, empty if none.

	Returns:
		bool: True if both values are the same date-time, False otherwise. If return_errors is True, a tuple (bool, list of str).
	'''
	result, errors = _compare_datetimes(test_value, reference_value, input_format)
	outcome = result == "equal"
	return (outcome, errors) if kwargs.get("return_errors", False) else outcome

def is_datetime_not_equal_to(test_value, reference_value, input_format=None, **kwargs):
	'''
	Compares two date-time values to check if they are not equal. Both values are always validated and are compared only if they are in the same format. Null values return False.
	If either value is not a real date/time, the two are not in the same format, or the format is ambiguous (e.g. '05-04-2026' without an input_format) function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise inequality of column values.

	Args:
		test_value (str): The first value to compare.
		reference_value (str): The second value to compare.
		input_format (str): The format both values must be in, a key of DATETIME_FORMAT_REGEX. Auto-detected if not given.

	Optional kwargs:
		return_errors (bool): If True, returns a tuple (result, errors) where errors is the list of error messages generated by the helper functions, empty if none.

	Returns:
		bool: True if the two values are different date-times, False otherwise. If return_errors is True, a tuple (bool, list of str).
	'''
	result, errors = _compare_datetimes(test_value, reference_value, input_format)
	outcome = result in ("before", "after")
	return (outcome, errors) if kwargs.get("return_errors", False) else outcome

def is_datetime_before(test_value, reference_value, input_format=None, **kwargs):
	'''
	Compares two date-time values to check if test value is before reference value. Both values are always validated and are compared only if they are in the same format. Null values return False.
	If either value is not a real date/time, the two are not in the same format, or the format is ambiguous (e.g. '05-04-2026' without an input_format) function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise ordering of column values.

	Args:
		test_value (str): The first value to compare.
		reference_value (str): The second value to compare.
		input_format (str): The format both values must be in, a key of DATETIME_FORMAT_REGEX. Auto-detected if not given.

	Optional kwargs:
		return_errors (bool): If True, returns a tuple (result, errors) where errors is the list of error messages generated by the helper functions, empty if none.

	Returns:
		bool: True if test value is strictly before reference value, False otherwise. If return_errors is True, a tuple (bool, list of str).
	'''
	result, errors = _compare_datetimes(test_value, reference_value, input_format)
	outcome = result == "before"
	return (outcome, errors) if kwargs.get("return_errors", False) else outcome

def is_datetime_on_or_before(test_value, reference_value, input_format=None, **kwargs):
	'''
	Compares two date-time values to check if test value is on or before reference value. Both values are always validated and are compared only if they are in the same format. Null values return False.
	If either value is not a real date/time, the two are not in the same format, or the format is ambiguous (e.g. '05-04-2026' without an input_format) function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise ordering of column values.

	Args:
		test_value (str): The first value to compare.
		reference_value (str): The second value to compare.
		input_format (str): The format both values must be in, a key of DATETIME_FORMAT_REGEX. Auto-detected if not given.

	Optional kwargs:
		return_errors (bool): If True, returns a tuple (result, errors) where errors is the list of error messages generated by the helper functions, empty if none.

	Returns:
		bool: True if test value is before or equal to reference value, False otherwise. If return_errors is True, a tuple (bool, list of str).
	'''
	result, errors = _compare_datetimes(test_value, reference_value, input_format)
	outcome = result in ("before", "equal")
	return (outcome, errors) if kwargs.get("return_errors", False) else outcome

def is_datetime_after(test_value, reference_value, input_format=None, **kwargs):
	'''
	Compares two date-time values to check if test value is after reference value. Both values are always validated and are compared only if they are in the same format. Null values return False.
	If either value is not a real date/time, the two are not in the same format, or the format is ambiguous (e.g. '05-04-2026' without an input_format) function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise ordering of column values.

	Args:
		test_value (str): The first value to compare.
		reference_value (str): The second value to compare.
		input_format (str): The format both values must be in, a key of DATETIME_FORMAT_REGEX. Auto-detected if not given.

	Optional kwargs:
		return_errors (bool): If True, returns a tuple (result, errors) where errors is the list of error messages generated by the helper functions, empty if none.

	Returns:
		bool: True if test value is strictly after reference value, False otherwise. If return_errors is True, a tuple (bool, list of str).
	'''
	result, errors = _compare_datetimes(test_value, reference_value, input_format)
	outcome = result == "after"
	return (outcome, errors) if kwargs.get("return_errors", False) else outcome

def is_datetime_on_or_after(test_value, reference_value, input_format=None, **kwargs):
	'''
	Compares two date-time values to check if test value is on or after reference value. Both values are always validated and are compared only if they are in the same format. Null values return False.
	If either value is not a real date/time, the two are not in the same format, or the format is ambiguous (e.g. '05-04-2026' without an input_format) function returns `False`.
	Note: this function can be applied across two dataframe columns to check for row-wise ordering of column values.

	Args:
		test_value (str): The first value to compare.
		reference_value (str): The second value to compare.
		input_format (str): The format both values must be in, a key of DATETIME_FORMAT_REGEX. Auto-detected if not given.

	Optional kwargs:
		return_errors (bool): If True, returns a tuple (result, errors) where errors is the list of error messages generated by the helper functions, empty if none.

	Returns:
		bool: True if test value is after or equal to reference value, False otherwise. If return_errors is True, a tuple (bool, list of str).
	'''
	result, errors = _compare_datetimes(test_value, reference_value, input_format)
	outcome = result in ("after", "equal")
	return (outcome, errors) if kwargs.get("return_errors", False) else outcome
