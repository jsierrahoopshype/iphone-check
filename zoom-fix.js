(function(){
  if(!(window.CSS&&CSS.supports&&CSS.supports('-webkit-touch-callout','none')))return;
  var held=new Map(),skip=/^(checkbox|radio|range|button|submit|reset|hidden|file|color|image)$/;
  function field(e){
    var t=e.composedPath?e.composedPath()[0]:e.target,l;
    if(!t||!t.closest)return null;
    t=t.closest('input,select,textarea')||((l=t.closest('label'))&&l.control);
    return t&&/^(INPUT|SELECT|TEXTAREA)$/.test(t.tagName)&&!skip.test(t.type)?t:null;
  }
  function grow(t){
    if(!t||held.has(t)||parseFloat(getComputedStyle(t).fontSize)>=16)return;
    held.set(t,[t.style.getPropertyValue('font-size'),t.style.getPropertyPriority('font-size')]);
    t.style.setProperty('font-size','16px','important');
  }
  function back(t){
    var was=held.get(t);
    if(!was)return;
    held.delete(t);
    if(was[0])t.style.setProperty('font-size',was[0],was[1]);else t.style.removeProperty('font-size');
  }
  addEventListener('touchstart',function(e){
    var t=field(e);
    grow(t);
    if(t)setTimeout(function(){var r=t.getRootNode();if(r.activeElement!==t)back(t);},1200);
  },{capture:true,passive:true});
  addEventListener('focusin',function(e){grow(field(e));},true);
  addEventListener('focusout',function(e){var t=field(e);if(t)back(t);},true);
})();
