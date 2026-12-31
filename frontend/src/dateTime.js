// Dates and times on the platform are shown and entered in the organization's timezone
// (`organizationTimezone` in the app context), whatever the viewer's own is. The API
// always takes and returns UTC.

const FALLBACK_TIME_ZONE = 'UTC';

// The server may know a timezone name that the browser doesn't, and Intl throws on
// those. UTC is then the honest choice, because every formatted time names its zone.
export const supportedTimeZone = (timeZone) => {
    if (!timeZone) return FALLBACK_TIME_ZONE;
    try {
        new Intl.DateTimeFormat('en-US', { timeZone });
        return timeZone;
    } catch {
        return FALLBACK_TIME_ZONE;
    }
};

export const formatDateTime = (value, timeZone, emptyText = '-') => {
    if (!value) return emptyText;
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return date.toLocaleString(undefined, { timeZone: supportedTimeZone(timeZone), timeZoneName: 'short' });
};

const wallClock = (date, timeZone) => {
    const parts = new Intl.DateTimeFormat('en-US', {
        timeZone,
        calendar: 'gregory',
        numberingSystem: 'latn',
        hourCycle: 'h23',
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
    }).formatToParts(date);
    return Object.fromEntries(parts.map(({ type, value }) => [type, value]));
};

// The value for a datetime-local input: the wall clock in `timeZone` at that moment.
export const toDateTimeInputValue = (value, timeZone) => {
    if (!value) return '';
    const { year, month, day, hour, minute } = wallClock(new Date(value), supportedTimeZone(timeZone));
    return `${year.padStart(4, '0')}-${month}-${day}T${hour}:${minute}`;
};

const offsetAt = (timestamp, timeZone) => {
    const { year, month, day, hour, minute, second } = wallClock(new Date(timestamp), timeZone);
    return Date.UTC(year, month - 1, day, hour, minute, second) - Math.floor(timestamp / 1000) * 1000;
};

const DAY = 24 * 60 * 60 * 1000;

// The moment at which clocks in `timeZone` show the datetime-local value `inputValue`.
// When the clocks go back a time happens twice, and this picks the first. When they go
// forward an hour is skipped, and a time in it moves on by that hour. Date does the
// same for the browser's own timezone.
export const fromDateTimeInputValue = (inputValue, timeZone) => {
    const zone = supportedTimeZone(timeZone);
    const asUtc = Date.parse(`${inputValue}Z`);
    if (Number.isNaN(asUtc)) return new Date(NaN);
    const before = asUtc - offsetAt(asUtc - DAY, zone);
    const after = asUtc - offsetAt(asUtc + DAY, zone);
    const matches = (timestamp) => timestamp + offsetAt(timestamp, zone) === asUtc;
    return new Date(!matches(before) && matches(after) ? after : before);
};
