import { useEffect, useRef } from 'react';

/**
 * A ref for the element that announces what just happened - a result or an error - which
 * takes keyboard focus each time `value` becomes a new truthy value. Give the element
 * `tabIndex={-1}`. Errors are kept as objects, so that repeating the same mistake is a new
 * value and moves focus again.
 */
export const useFocusWhen = (value) => {
    const ref = useRef(null);
    useEffect(() => {
        if (value) ref.current?.focus();
    }, [value]);
    return ref;
};
