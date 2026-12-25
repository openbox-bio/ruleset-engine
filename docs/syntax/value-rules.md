# Value Rules

Value rules are the building blocks of a RuleSet data quality schema. Each rule checks exactly one property of a column's values, and you combine rules to describe what valid data looks like for that column. A few ideas shape how they work:

- **One rule, one check.** Rules are atomic. `is unique` checks only uniqueness and `has value type integer` checks only the type. A rule never checks anything you didn't ask for, so each rule is easy to read, and a failure points to one clear cause.
- **Stack rules to build up a schema.** A column can have as many rules as you need, and every rule must pass for the column to be valid. Rules are evaluated independently, so their order does not matter.
- **Develop the schema iteratively.** Start with the checks you are sure about, often just a value type for each column. Run `ruleset-engine`, review the [log file](log-file.md), and add rules as you learn more about the data. Columns that are listed in `column names in [ … ]` but have no value rules yet are flagged with a warning in the log, which gives you a running list of what is still unchecked.
- **Change stringency one line at a time.** To tighten a schema, add a rule. To loosen it, delete one. Because rules don't depend on each other, the rest of the schema is unaffected, and the same rules file can grow from a quick first-pass check into a strict specification.
- **Nothing is implicit.** Data is only checked by the rules you write, and it is never modified.

For example, a first pass at a `Rank` column might only confirm the type:
```
column: 'Rank'
has value type integer
```
Once you know the values should also be positive, add one line:
```
column: 'Rank'
has value type integer
is > 0
```

To apply the same rules to several columns, use [rule blocks](rule-blocks.md). To apply rules only when another column has a particular value, use [conditional validation](conditional-validation.md).

**Block Syntax:**
```
column: <ColumnName>
<ValueRule1>
<ValueRule2>
    …
```
**Example:**
```
column: 'age'
has value type integer
is >= 0
is <= 120
```

#### Data Type & Format

**`has value type <ValueType>`**
```
has value type string
```
Accepted value types:

| Value Type     | Description                                                                                                 |
| -------------- | ----------------------------------------------------------------------------------------------------------- |
| string         | Text-based data (e.g., names, addresses, categories).                                                       |
| integer        | Whole numbers without decimal points (e.g., 1, 42, -10).                                                    |
| floating point | Decimal numbers (e.g., 3.14, -0.01, 2.718).                                                                 |
| boolean        | True/False values (e.g., true, false).                                                                      |
| date-time      | Date or timestamp values (e.g., 2023-12-25, 2025-03-27T14:00:00). See supported formats below.              |
| scientific     | Numbers expressed in scientific notation (e.g., 1.23e-4).                                                   |
| complex        | Complex numbers with real and imaginary parts (e.g., 3+4j).                                                 |

**`has format <FormatType>`**
```
has format YYYY-MM-DD
```
Applies only to the `date-time` type. Supported date-time formats:

[`HH:mm:ss`, `HH:mm`, `hh:mm:ss AM/PM`, `hh:mm AM/PM`, `HHmmss`, `YYYY-MM-DD HH:mm:ss`,
`YYYY-MM-DDTHH:mm:ss`, `YYYY-MM-DD HH:mm`, `YYYY-MM-DDTHH:mm`, `DD/MM/YYYY HH:mm:ss`,
`MM-DD-YYYY hh:mm:ss AM/PM`, `YYYY/MM/DD HH:mm:ss`, `YYYY-MM-DDTHH:mm:ss.sssZ`,
`YYYY-MM-DDTHH:mm:ss+hh:mm`, `YYYY-MM-DD`, `MM-DD-YYYY`, `DD-MM-YYYY`, `YYYY/MM/DD`,
`MM/DD/YYYY`, `DD/MM/YYYY`, `YYYY.MM.DD`, `MM.DD.YYYY`, `DD.MM.YYYY`, `YYYYMMDD`, `YYYY`]

*Other formats for geolocation and currency data will be added in future.*

#### Presence & Uniqueness

**`is required`**
```
is required
```
**`is unique`**
```
is unique
```
**`is null`** / **`is not null`**
```
is null
is not null
```

#### Pattern & Membership

**`has pattern /…/`**
```
has pattern /^[A-Z]{2}\d{4}$/
```
**`is in [ … ]`** / **`is not in [ … ]`**
```
is in ['Active', 'Pending', 'Closed']
is not in ['Cancelled', 'Deleted']
```

#### Exact Value Comparisons

**`is "<string>"`** / **`is not "<string>"`**
```
is "USA"
is not "N/A"
```
**`is == <NUMBER>`** / **`is != <NUMBER>`**
```
is == 100
is != 0
```

#### Numeric Bounds

**`is > <NUMBER>`** / **`is < <NUMBER>`**
```
is > 0
is < 100
```
**`is >= <NUMBER>`** / **`is <= <NUMBER>`**
```
is >= 0
is <= 120
```

**Local tolerance:** `is ==`, `is !=`, and the bound comparisons above respect tolerance (see [Global Settings](global-settings.md) for how tolerance works). You can set a tolerance local to one column's comparisons, which takes precedence over any specified global tolerance:
```
set tolerance at 0.0000001
set tolerance at 1E-06
```

#### Length Constraints

**`has length <INT>`**
```
has length 5
```
**`has min length <INT>`** / **`has max length <INT>`**
```
has min length 3
has max length 10
```

#### String Affixes & Substrings

**`starts with "<string>"`** / **`ends with "<string>"`**
```
starts with "ABC"
ends with ".csv"
```
**`includes "<string>"`** / **`does not include "<string>"`**
```
includes "urgent"
does not include "spam"
```

#### Precision Rules

**`has <INT> significant digits`**
```
has 3 significant digits
```
**`has <INT> decimal places`**
```
has 2 decimal places
```

#### Date-Time Validation Rules

Date-time values are harder to validate than numbers or text. The same moment can be written in several ways, a written value can have more than one meaning, and a clock reading means nothing without a time zone. The rules in this section compare each value in a column with a reference value. Keep these points in mind when you write them:

- **Many formats.** A RuleSet date-time rule accepts the formats listed under [`has format`](#data-type--format), such as `YYYY-MM-DD`, `MM/DD/YYYY`, or `hh:mm AM/PM`. *The reference value determines the format*. A value must be in the same format as its reference. A valid date in a different format fails with a "not in the same format" error, even if it represents the same moment.
- **Ambiguous dates.** `05-04-2026` could be 5 April or 4 May, depending on whether the format is `DD-MM-YYYY` or `MM-DD-YYYY`. Rules have no way to specify a format, so choose references that only one format can read, such as `15-06-2024`, where the day is greater than 12. If a reference is ambiguous and the two readings give different results, the rule fails with an "ambiguous" error.
- **Time zones.** A value with a UTC offset, such as `2024-05-22T10:22:00+01:00`, refers to a single moment. Values with offsets are compared by that moment in UTC, so the local clock time alone does not decide the result. `Z` (for example, `.000Z`) and `+00:00` are separate formats, so a value in one cannot be compared with a reference in the other. A value with no offset cannot be compared with a value that has one.
- **Partial values.** A time-only value compares the time of day. A date-only value compares the calendar date. A year-only value (`YYYY`) compares the year.
- **Real dates and times only.** Values are checked against the calendar and clock. `2024-02-30`, `31/04/2024`, and `25:00:00` all fail, even though they match a format's shape.
- **Empty cells.** An empty cell does not satisfy a date-time comparison rule. Add `is not null` if blanks should be reported separately.

---

**`is at` / `is on`**

Passes when the value is equal to the reference. `is at` and `is on` are interchangeable, so use whichever reads better. Equality compares the full value, so `is on '2024-05-22'` matches only a date-only value of `2024-05-22`.
```
is at <reference>
is on <reference>
```
**Examples:**
```
is at '10:22 PM'                              // time
is on '2024-05-22'                            // date
is at '2024-05-22T10:22:00+01:00'             // date-time with UTC offset
```

---

**`is not at` / `is not on`**

Passes when the value is not equal to the reference. Values that are invalid or in a different format still fail.
```
is not at <reference>
is not on <reference>
```
**Examples:**
```
is not at '10:22 PM'                          // time
is not on '2024-05-22'                        // date
is not at '2024-05-22T10:22:00+01:00'         // date-time with UTC offset
```

---

**`is before`**

Passes when the value is strictly earlier than the reference. A value equal to the reference fails.
```
is before <reference>
```
**Examples:**
```
is before '10:22 PM'                          // time
is before '2024-05-22'                        // date
is before '2024-05-22T10:22:00+01:00'         // date-time with UTC offset
```

---

**`is after`**

Passes when the value is strictly later than the reference. A value equal to the reference fails.
```
is after <reference>
```
**Examples:**
```
is after '10:22 PM'                           // time
is after '2024-05-22'                         // date
is after '2024-05-22T10:22:00+01:00'          // date-time with UTC offset
```

---

**`is on or before`**

Passes when the value is earlier than or equal to the reference.
```
is on or before <reference>
```
**Examples:**
```
is on or before '10:22 PM'                    // time
is on or before '2024-05-22'                  // date
is on or before '2024-05-22T10:22:00+01:00'   // date-time with UTC offset
```

---

**`is on or after`**

Passes when the value is later than or equal to the reference.
```
is on or after <reference>
```
**Examples:**
```
is on or after '10:22 PM'                     // time
is on or after '2024-05-22'                   // date
is on or after '2024-05-22T10:22:00+01:00'    // date-time with UTC offset
```

---
