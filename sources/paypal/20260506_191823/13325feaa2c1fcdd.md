[](https://developer.paypal.com/)
[Home](https://developer.paypal.com/ "Navigate to Home")
[Rest APIs](https://developer.paypal.com/api/rest/ "Navigate to Rest APIs")
[JavaScript SDK](https://developer.paypal.com/sdk/js/ "Navigate to JavaScript SDK")
[Mobile SDKs](https://developer.paypal.com/sdk/mobile/ "Navigate to Mobile SDKs")
[NVP/SOAP APIs](https://developer.paypal.com/api/nvp-soap/ "Navigate to NVP/SOAP APIs")
[GraphQL API](https://graphql.braintreepayments.com/ "Navigate to GraphQL API")
[JavaScript SDK](https://developer.paypal.com/sdk/js/)
  * [Script Configuration](https://developer.paypal.com/sdk/js/configuration/)
  * [Complete Reference](https://developer.paypal.com/sdk/js/reference/)
  * [Performance Optimization](https://developer.paypal.com/sdk/js/performance/)
  * [Best Practices](https://developer.paypal.com/sdk/js/best-practices/)


OpenAI iconAsk ChatGPT
#  [](https://developer.paypal.com/sdk/js/best-practices/#best-practices) Best Practices
SDKCURRENT
Last updated: Feb 4th, 1:28pm
**Important:** This documentation covers the JavaScript SDK v5 with the `CardFields` component. For the legacy `HostedFields` component, see the [archived reference](https://developer.paypal.com/sdk/js/v1/reference/ "external link").
[Content Security Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP "external link") (CSP) is a security measure that helps prevent a range of attacks on a website, including Cross Site Scripting (XSS), clickjacking, and other code injection attacks. CSP adds a special HTTP header to web pages that tells the browser to load only approved content sources for each type of resource, such as scripts, stylesheets, and images. By enforcing these restrictions, CSP limits the potential attack vectors for malicious actors. 
To integrate PayPal's JavaScript SDK, you need to add PayPal's script sources to your CSP's approved list so the browser trusts the scripts to handle transactions. You reduce the risk of XSS and similar attacks by ensuring that only scripts from trusted PayPal sources can run.
  

### Our CSP recommendation: use 'unsafe-inline'
**Note:** If you prefer to not use `'unsafe-inline'` see the following **Using a nonce instead of 'unsafe-inline'** section for more details.  
| Value  | Description  |  
| --- | --- |  
| `child-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com`  |  
| `connect-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com`  |  
| `frame-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com`  |  
| `img-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com data:`  |  
| `script-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com 'unsafe-inline'`  |  
| `style-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com 'unsafe-inline'`  |  
  

#### Example CSP

```


1default-src 'self'; script-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com 'unsafe-inline'; connect-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com; child-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com; frame-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com; img-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com data:; style-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com 'unsafe-inline';


```

### Using a nonce instead of 'unsafe-inline'  

Using a nonce with your CSP is safer than `'unsafe-inline'`. A nonce is a random string added to a script or style tag and in the CSP header, permitting specific inline scripts or styles while blocking others. This method is more secure than `'unsafe-inline'`, which can create potential security risks.
  

### Our CSP recommendation: use a nonce
**Note:** When using a nonce, be sure to pass the nonce into your JS SDK script. See the following **Adding nonce to your JS SDK integration** section for more details.  
| Value  | Description  |  
| --- | --- |  
| `child-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com`  |  
| `connect-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com`  |  
| `frame-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com`  |  
| `img-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com data:`  |  
| `script-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com nonce-YOUR_NONCE`  |  
| `style-src`  | `*.paypal.com *.paypalobjects.com *.venmo.com nonce-YOUR_NONCE`  |  
  

#### Example CSP  


```


1default-src 'self'; script-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com nonce-aus44zz6eg; connect-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com; child-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com; frame-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com; img-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com data:; style-src 'self' *.paypal.com *.paypalobjects.com *.venmo.com nonce-aus44zz6eg;


```

### Adding nonce to your JS SDK integration
  1. Vanilla JS
  2. React (JS)
  3. ES Module



```


1<script nonce="YOUR_NONCE" data-csp-nonce="YOUR_NONCE" src="https://www.paypal.com/sdk/js?client-id=test" />


2<script nonce="YOUR_NONCE">


3          paypal.Buttons().render('#paypal-button');


4</script>


```

##  [](https://developer.paypal.com/sdk/js/best-practices/#cross-origin-opener-policy) Cross-Origin-Opener-Policy
Cross-Origin-Opener-Policy (COOP) is a security feature that helps prevent cross-origin attacks, such as cross-site scripting (XSS) and data leaks. It allows a web application to control how it interacts with other browsing contexts, like iframes and popups, from different origins.
By setting a COOP header, a website can ensure that its documents can only be opened by documents from the same origin. This can help isolate the web application from potentially malicious content loaded from different origins, enhancing security and user privacy.
If you are using the PayPal Web SDK on your webpage, we recommend that you set the header to `Cross-Origin-Opener-Policy: same-origin-allow-popups`.
For more details, you can refer to the [Cross-Origin-Opener-Policy](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cross-Origin-Opener-Policy "external link") documentation
[Reference](https://developer.paypal.com/reference/)[PayPal.com](https://www.paypal.com)[Privacy](https://www.paypal.com/myaccount/privacy/privacyhub?_ga=1.14097599.947497879.1704302180)[Cookies](https://www.paypal.com/myaccount/privacy/cookiePrefs?_ga=1.20912176.947497879.1704302180)[Support](https://developer.paypal.com/support/)[Legal](https://www.paypal.com/us/webapps/mpp/ua/legalhub-full?_ga=1.20912176.947497879.1704302180)[Contact](https://www.paypal.com/us/smarthelp/contact-us?_ga=1.20912176.947497879.1704302180)
#### If you accept cookies, we'll use them to improve and customise your experience and enable our partners to show you personalised PayPal ads when you visit other sites. [Manage cookies and learn more](https://www.paypal.com/myaccount/privacy/cookiePrefs?locale=en_GB)
AcceptDecline
Close
